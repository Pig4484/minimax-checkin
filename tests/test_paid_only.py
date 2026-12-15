"""v1.0.3 付費專屬簽到偵測測試。

背景：MiniMax 將每日簽到改為付費專屬後，免費帳號不再出現簽到按鈕，
也不再呼叫 signin/status；舊流程會空等逾時再以顯示視窗重試一次。
本測試鎖定三件事：方案判定正確、免費→PAID_ONLY 不重試、
載入失敗→FAILED(load_failed) 不重試 headed 且不會誤判重登。
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from types import SimpleNamespace

import pytest
from playwright.async_api import TimeoutError as PlaywrightTimeout

from app.config import AppConfig
from app.constants import (
    LOGIN_STATE_SIGNED_IN,
    SIGNIN_CARD,
    UPGRADE_BUTTON,
    RunStatus,
    run_status_text,
)
from app.core import engine as engine_module
from app.core import selectors
from app.core.account import AccountManager, today_text
from app.core.checkin import CheckinOutcome, run_account_checkin
from app.core.engine import CheckinEngine
from app.core.scheduler import Scheduler
from app.core.state import RunStateStore

# 2026-12-14 實測免費帳號的真實回應形狀（只保留方案相關欄位）
FREE_MEMBERSHIP = {
    "plan_type": 1,
    "plan_name": "",
    "subscription_type": "none",
    "expires_at": 0,
    "can_upgrade": False,
    "is_pro_builder": False,
    "daily_login_gift_credit_remaining": 0,
    "will_renewal": False,
    "base_resp": {"status_code": 0, "status_msg": "success"},
}
FREE_USER_INFO = {"data": {"userInfo": {"vipInfo": {"type": 0, "expireTime": 0}}}}
PAID_MEMBERSHIP = {
    "plan_type": 3,
    "plan_name": "Pro",
    "subscription_type": "monthly",
    "expires_at": 1893456000,
    "base_resp": {"status_code": 0, "status_msg": "success"},
}


# --- 方案判定（純函式） -------------------------------------------------------


def test_plan_state_free_from_real_payloads():
    assert selectors.plan_state(FREE_MEMBERSHIP, FREE_USER_INFO) == "free"
    assert selectors.plan_state(FREE_MEMBERSHIP) == "free"
    assert selectors.plan_state(None, FREE_USER_INFO) == "free"


def test_plan_state_paid_wins_over_free():
    assert selectors.plan_state(PAID_MEMBERSHIP, FREE_USER_INFO) == "paid"
    assert selectors.plan_state(PAID_MEMBERSHIP) == "paid"


def test_plan_state_unknown_without_evidence():
    assert selectors.plan_state(None, None) == "unknown"
    assert selectors.plan_state({}, {}) == "unknown"
    assert selectors.plan_state({"base_resp": {"status_code": 7}}) == "unknown"


def test_payload_says_paid_only():
    assert selectors.payload_says_paid_only(
        {"statusInfo": {"code": 403, "message": "Paid plan required"}}
    )
    assert selectors.payload_says_paid_only({"data": {"plan_required": True}})
    assert (
        selectors.payload_says_paid_only(
            {"statusInfo": {"code": 0, "message": "Success"}}
        )
        is False
    )
    assert selectors.payload_says_paid_only(None) is False


def test_paid_only_status_properties():
    assert RunStatus.PAID_ONLY.is_ok is False
    assert RunStatus.PAID_ONLY.retriable is False
    assert run_status_text(RunStatus.PAID_ONLY)  # 有三語對應字串（i18n 完整性另有測試把關）


# --- 設定旗標 -----------------------------------------------------------------


def test_paid_notice_defaults_and_roundtrip(temp_root):
    cfg = AppConfig()
    assert cfg.paid_checkin_notice_seen is False
    cfg.paid_checkin_notice_seen = True
    cfg.save()
    assert AppConfig.load().paid_checkin_notice_seen is True


def test_old_config_without_flag_defaults_to_unseen():
    cfg = AppConfig.from_dict({"daily_time": "09:00"})
    assert cfg.paid_checkin_notice_seen is False


def test_paid_notice_pending_helper():
    from app.ui.main_window import paid_notice_pending

    assert paid_notice_pending(SimpleNamespace(paid_checkin_notice_seen=False)) is True
    assert paid_notice_pending(SimpleNamespace(paid_checkin_notice_seen=True)) is False
    assert paid_notice_pending(SimpleNamespace()) is True


# --- 簽到流程（替身頁面） -----------------------------------------------------


class _Cfg:
    timeout_seconds = 5
    keep_browser_open = False


class _FakeResponse:
    def __init__(self, url, payload):
        self.url = url
        self._payload = payload

    async def json(self):
        return self._payload


class _FakeLocator:
    def __init__(self, page, selector):
        self._page = page
        self._selector = selector

    @property
    def first(self):
        return self

    async def count(self):
        return self._page.counts.get(self._selector, 0)

    async def is_visible(self):
        return self._page.counts.get(self._selector, 0) > 0


class _FakePage:
    """具備 response 監聽註冊能力的替身頁（走 collector 路徑）。"""

    url = "https://agent.minimax.io/"

    def __init__(self, responses=(), goto_error=None):
        self.counts = {
            SIGNIN_CARD: 0,
            UPGRADE_BUTTON: 1,
            LOGIN_STATE_SIGNED_IN: 1,
        }
        self._responses = list(responses)
        self._goto_error = goto_error
        self._handler = None
        self.closed = False

    def on(self, event, handler):
        assert event == "response"
        self._handler = handler

    def locator(self, selector):
        return _FakeLocator(self, selector)

    def is_closed(self):
        return self.closed

    async def evaluate(self, expr):
        return "fake-token"

    async def goto(self, *args, **kwargs):
        if self._goto_error is not None:
            self.closed = True
            raise self._goto_error
        for resp in self._responses:
            self._handler(resp)
        return None


class _FakeContext:
    def __init__(self, page):
        self._page = page

    async def new_page(self):
        return self._page

    async def close(self):
        return None


class _FakeBrowser:
    def __init__(self, page):
        self._page = page

    async def new_context(self, account, cfg):
        return _FakeContext(self._page)

    async def update_state(self, account, context):
        return None


def _run_with_page(temp_root, page):
    manager = AccountManager(encrypt=False)
    account = manager.add("A")
    manager.save_state(account, {"cookies": [], "origins": []})
    return asyncio.run(
        run_account_checkin(manager, _FakeBrowser(page), account, _Cfg(), diag_folder=temp_root)
    )


def test_free_account_is_paid_only_not_load_failure(temp_root):
    page = _FakePage(
        responses=[
            _FakeResponse(
                "https://agent.minimax.io/v1/api/user/info?x=1", FREE_USER_INFO
            ),
            _FakeResponse(
                "https://agent.minimax.io/matrix/api/v1/commerce/get_membership_info?x=1",
                FREE_MEMBERSHIP,
            ),
        ]
    )
    outcome = _run_with_page(temp_root, page)
    assert outcome.status == RunStatus.PAID_ONLY
    assert outcome.detail["category"] == "paid_only"
    assert outcome.detail["plan_state"] == "free"
    assert outcome.detail["upgrade_button_visible"] is True
    # 診斷證據檔只含方案欄位，不得夾帶 token
    evidence = json.loads((temp_root / "paid_only.json").read_text("utf-8"))
    assert evidence["plan_state"] == "free"
    assert "token" not in (temp_root / "paid_only.json").read_text("utf-8").lower()


def test_goto_timeout_is_load_failed_not_paid_only_or_relogin(temp_root):
    page = _FakePage(goto_error=PlaywrightTimeout("Timeout 30000ms exceeded"))
    outcome = _run_with_page(temp_root, page)
    assert outcome.status == RunStatus.FAILED
    assert outcome.detail["category"] == "load_failed"
    assert "重新登入" not in outcome.message and "重新登录" not in outcome.message


# --- 引擎：不 headed 重試 ------------------------------------------------------


def _engine_with_fake_checkin(temp_root, outcomes):
    cfg = AppConfig()
    cfg.headless = True
    cfg.fallback_headed = True
    accounts = AccountManager(encrypt=False)
    account = accounts.add("A")
    calls: list[bool] = []

    async def fake_checkin(_mgr, _browser, _acct, run_cfg, diag_folder=None, cancel=None):
        calls.append(bool(run_cfg.headless))
        return outcomes.pop(0)

    counter = {"n": 0}

    async def counting_checkin(*args, **kwargs):
        counter["n"] += 1
        return await fake_checkin(*args, **kwargs)

    engine = CheckinEngine(cfg, accounts, SimpleNamespace(operation=None), RunStateStore())
    return engine, account, counter, counting_checkin


@pytest.mark.parametrize(
    "first_outcome",
    [
        CheckinOutcome(RunStatus.PAID_ONLY, message="paid", detail={"category": "paid_only"}),
        CheckinOutcome(
            RunStatus.FAILED, message="load", detail={"category": "load_failed"}
        ),
    ],
)
def test_engine_does_not_retry_headed_for_paid_or_loadfail(temp_root, monkeypatch, first_outcome):
    engine, account, counter, fake = _engine_with_fake_checkin(temp_root, [first_outcome])
    monkeypatch.setattr(engine_module, "run_account_checkin", fake)
    results = asyncio.run(engine.run("manual", only_ids=[account.id]))
    assert counter["n"] == 1, "paid_only / load_failed 不應改用顯示視窗重試"
    assert results[0]["status"] == first_outcome.status.value
    assert account.last_status == first_outcome.status.value


def test_engine_still_retries_headed_for_generic_failure(temp_root, monkeypatch):
    outcomes = [
        CheckinOutcome(RunStatus.FAILED, message="boom"),
        CheckinOutcome(RunStatus.ALREADY, message="今日已簽到"),
    ]
    engine, account, counter, fake = _engine_with_fake_checkin(temp_root, outcomes)
    monkeypatch.setattr(engine_module, "run_account_checkin", fake)
    asyncio.run(engine.run("manual", only_ids=[account.id]))
    assert counter["n"] == 2, "一般失敗仍應保留 headed 重試（對照組）"


# --- 排程：當日不再重試 --------------------------------------------------------


def test_scheduler_pending_excludes_paid_only_but_not_load_failed():
    today = datetime.now().strftime("%Y-%m-%d")

    def stub(status):
        return SimpleNamespace(
            signed_in_today=False, last_status=status, last_run_at=f"{today} 09:00:00"
        )

    class FakeAccounts:
        def __init__(self, items):
            self._items = items

        def enabled_accounts(self):
            return self._items

    paid, loadfail, fresh = stub("paid_only"), stub("failed"), stub("")
    scheduler = Scheduler(AppConfig(), None, FakeAccounts([paid, loadfail, fresh]), None)  # type: ignore[arg-type]
    pending = scheduler._pending_accounts()  # pylint: disable=protected-access
    assert paid not in pending
    assert loadfail in pending and fresh in pending
