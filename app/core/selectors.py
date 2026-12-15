"""簽到介面的選擇器引擎：多候選選擇器 + 文字啟發式 + 結構指紋（抗改版）。"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any

from app.constants import (
    CLAIM_BUTTON_CANDIDATES,
    CLAIMED_TEXT_PATTERN,
    CLAIM_TEXT_PATTERN,
    SIGNIN_CARD,
    DayStatus,
)

_CLAIM_TEXT_RE = re.compile(CLAIM_TEXT_PATTERN, re.I)
_CLAIMED_TEXT_RE = re.compile(CLAIMED_TEXT_PATTERN, re.I)


@dataclass
class ButtonMatch:
    """命中的簽到按鈕。"""

    selector: str
    kind: str
    text: str = ""
    aria: str = ""
    disabled: bool = False
    candidates: int = 1
    locator: Any = None  # Playwright Locator（不序列化，供點擊用）

    @property
    def label(self) -> str:
        return self.aria or self.text

    @property
    def looks_claimed(self) -> bool:
        return self.disabled or bool(_CLAIMED_TEXT_RE.search(f"{self.aria} {self.text}"))


async def panel_present(page) -> bool:
    try:
        return await page.locator(SIGNIN_CARD).count() > 0
    except Exception:
        return False


async def _describe(locator) -> tuple[str, str, bool] | None:
    try:
        if not await locator.is_visible():
            return None
        text = (await locator.inner_text() or "").strip()
        aria = (await locator.get_attribute("aria-label") or "").strip()
        disabled = await locator.is_disabled()
    except Exception:
        return None
    return text, aria, disabled


async def find_claim_button(page) -> ButtonMatch | None:
    """依序嘗試候選選擇器與文字啟發式，回傳第一個可見的簽到按鈕。"""
    for selector in CLAIM_BUTTON_CANDIDATES:
        try:
            locator = page.locator(selector)
            count = await locator.count()
        except Exception:
            continue
        for index in range(count):
            info = await _describe(locator.nth(index))
            if info is None:
                continue
            text, aria, disabled = info
            kind = "class" if "signin-claim-button" in selector else "testid"
            return ButtonMatch(selector, kind, text, aria, disabled, count, locator.nth(index))

    if await panel_present(page):
        try:
            buttons = page.locator(f'{SIGNIN_CARD} button, {SIGNIN_CARD} [role="button"]')
            count = await buttons.count()
        except Exception:
            count = 0
        for index in range(count):
            locator = buttons.nth(index)
            info = await _describe(locator)
            if info is None:
                continue
            text, aria, disabled = info
            joined = f"{text} {aria}"
            if _CLAIMED_TEXT_RE.search(joined):
                continue
            if "close" in aria.lower() or "about" in aria.lower():
                continue
            if _CLAIM_TEXT_RE.search(joined):
                return ButtonMatch(
                    f"{SIGNIN_CARD} button[text-match]",
                    "text",
                    text,
                    aria,
                    disabled,
                    count,
                    locator,
                )

    try:
        buttons = page.locator("button, [role=button]")
        count = await buttons.count()
    except Exception:
        count = 0
    for index in range(min(count, 400)):
        locator = buttons.nth(index)
        info = await _describe(locator)
        if info is None:
            continue
        text, aria, disabled = info
        joined = f"{text} {aria}"
        if _CLAIMED_TEXT_RE.search(joined):
            continue
        if _CLAIM_TEXT_RE.search(joined):
            return ButtonMatch("button[text-match]", "heuristic", text, aria, disabled, count, locator)
    return None


async def button_state(page) -> str:
    """回傳 'available' / 'claimed' / 'missing'。"""
    match = await find_claim_button(page)
    if match is None:
        return "missing"
    return "claimed" if match.looks_claimed else "available"


def today_entry(status_payload: dict[str, Any] | None) -> dict[str, Any] | None:
    """從 signin/status 回應取出「今天」那一格。"""
    if not isinstance(status_payload, dict):
        return None
    data = status_payload.get("data") or {}
    for day in data.get("days") or []:
        if isinstance(day, dict) and day.get("is_today"):
            return day
    return None


def status_code_of(payload: dict[str, Any] | None) -> int | None:
    if not isinstance(payload, dict):
        return None
    code = (payload.get("base_resp") or {}).get("status_code")
    return code if isinstance(code, int) else None


def message_of(payload: dict[str, Any] | None) -> str:
    if not isinstance(payload, dict):
        return ""
    return str((payload.get("base_resp") or {}).get("status_msg") or "")


async def panel_days(page) -> list[dict[str, Any]]:
    """讀取面板上 7 天的視覺狀態（診斷用）。"""
    result: list[dict[str, Any]] = []
    for day_no in range(1, 8):
        try:
            locator = page.locator(f'[data-testid="signin-day-{day_no}"]')
            if await locator.count() == 0:
                continue
            cls = (await locator.get_attribute("class")) or ""
            result.append(
                {
                    "day_no": day_no,
                    "class": cls,
                    "today": "accent" in cls,
                    "text": (await locator.inner_text() or "").strip(),
                }
            )
        except Exception:
            continue
    return result


async def structural_fingerprint(page) -> str:
    """簽到相關元素的 tag+class+testid 指紋，用於偵測官方改版。"""
    try:
        raw = await page.evaluate(
            """() => {
                const nodes = [...document.querySelectorAll('[class*="signin"],[data-testid*="signin"]')];
                return nodes.map(n => n.tagName + '|' + (n.getAttribute('class') || '')
                    + '|' + (n.getAttribute('data-testid') || '')).sort().join('\\n');
            }"""
        )
    except Exception:
        return ""
    if not raw:
        return ""
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


async def heuristic_scan(page) -> dict[str, Any]:
    """掃描頁面上所有可疑元素（給 tools/probe.py 與診斷檔用）。"""
    candidates: list[dict[str, Any]] = []
    try:
        total = await page.locator("button, [role=button], a[href]").count()
    except Exception:
        total = 0
    for index in range(min(total, 500)):
        locator = page.locator("button, [role=button], a[href]").nth(index)
        info = await _describe(locator)
        if info is None:
            continue
        text, aria, disabled = info
        joined = f"{text} {aria}"
        if not (_CLAIM_TEXT_RE.search(joined) or _CLAIMED_TEXT_RE.search(joined)):
            continue
        try:
            cls = (await locator.get_attribute("class")) or ""
            testid = (await locator.get_attribute("data-testid")) or ""
        except Exception:
            cls = testid = ""
        candidates.append(
            {
                "text": text[:60],
                "aria": aria[:60],
                "disabled": disabled,
                "class": cls[:200],
                "testid": testid,
            }
        )
    return {
        "panel_present": await panel_present(page),
        "fingerprint": await structural_fingerprint(page),
        "days": await panel_days(page),
        "claim_candidates": candidates,
    }


# --- 方案判定（v1.0.3：簽到改付費專屬） -------------------------------------
# 實測免費帳號：get_membership_info 回 subscription_type="none"、plan_type=1、
# plan_name=""；user/info 回 vipInfo.type=0。付費判定優先於免費，避免任一過期快取誤判。


def _membership_state(payload: dict[str, Any] | None) -> str:
    if not isinstance(payload, dict):
        return "unknown"
    code = (payload.get("base_resp") or {}).get("status_code")
    if code not in (0, None):
        return "unknown"
    sub = str(payload.get("subscription_type") or "").strip().lower()
    plan_type = payload.get("plan_type")
    plan_name = str(payload.get("plan_name") or "").strip()
    if plan_name or (isinstance(plan_type, int) and plan_type > 1) or sub not in ("", "none", "free"):
        return "paid"
    if sub in ("none", "free") or plan_type == 1:
        return "free"
    return "unknown"


def _vip_state(payload: dict[str, Any] | None) -> str:
    if not isinstance(payload, dict):
        return "unknown"
    info = (payload.get("data") or {}).get("userInfo") or {}
    vip = info.get("vipInfo") if isinstance(info, dict) else None
    if not isinstance(vip, dict):
        return "unknown"
    vtype = vip.get("type")
    if isinstance(vtype, int) and vtype > 0:
        return "paid"
    if vtype == 0:
        return "free"
    return "unknown"


def plan_state(
    membership_payload: dict[str, Any] | None,
    user_info_payload: dict[str, Any] | None = None,
) -> str:
    """綜合 membership 與 user/info 回應判定方案：``free`` / ``paid`` / ``unknown``。

    任一來源顯示付費即視為付費（避免免費快取蓋過付費事實而誤判
    ``paid_only``）；兩者都無付費訊號但至少一者顯示免費才回 ``free``。
    """
    states = {_membership_state(membership_payload), _vip_state(user_info_payload)}
    if "paid" in states:
        return "paid"
    if "free" in states:
        return "free"
    return "unknown"


_PAID_ONLY_HINTS = (
    "paid", "plan required", "subscription required", "upgrade", "premium",
    "付費", "升級", "訂閱", "會員專屬",
)


def payload_says_paid_only(payload: dict[str, Any] | None) -> bool:
    """signin/status（或其他簽到 API）回應是否明示「僅付費方案可簽到」。

    判定：非 0 回應碼且訊息含付費/升級/訂閱字樣，或資料中帶
    ``plan_required``／``paid_only``／``subscription_required`` 類真值欄位。
    """
    if not isinstance(payload, dict):
        return False
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    for key in ("plan_required", "paid_only", "subscription_required", "require_paid_plan"):
        if data.get(key) is True or payload.get(key) is True:
            return True
    code = status_code_of(payload)
    message = message_of(payload)
    if code is None:
        # 部分端點改用 statusInfo{code,message} 包裝，一併兼容
        info = payload.get("statusInfo") if isinstance(payload.get("statusInfo"), dict) else {}
        alt_code = info.get("code")
        code = alt_code if isinstance(alt_code, int) else None
        message = message or str(info.get("message") or "")
    if code in (0, None):
        return False
    message = message.lower()
    if any(hint in message for hint in _PAID_ONLY_HINTS):
        return True
    return code in (401, 403) and any(
        hint in str(data.get("reason") or data.get("error") or "").lower()
        for hint in _PAID_ONLY_HINTS
    )


def membership_evidence(payload: dict[str, Any] | None) -> dict[str, Any]:
    """只保留方案相關欄位供診斷檔（不含任何 token／金鑰）。"""
    if not isinstance(payload, dict):
        return {}
    return {
        "plan_type": payload.get("plan_type"),
        "plan_name": payload.get("plan_name"),
        "subscription_type": payload.get("subscription_type"),
        "expires_at": payload.get("expires_at"),
    }


def day_status_text(status: int | None) -> str:
    if status is None:
        return "未知"
    try:
        return {
            DayStatus.LOCKED: "未解鎖",
            DayStatus.AVAILABLE: "可簽到",
            DayStatus.CLAIMED: "已領取",
        }.get(DayStatus(status), f"未知({status})")
    except ValueError:
        return f"未知({status})"
