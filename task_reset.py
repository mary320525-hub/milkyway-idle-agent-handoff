#!/usr/bin/env python3
from envkit import ROOT, TMP, PY
"""Reset Milky Way Idle task board toward target monsters, with a 20k gold cap."""
import argparse
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cdp import CDP, pick_page  # noqa: E402


TASK_SEL = ".RandomTask_randomTask__3B9fA"


def ev(client, expression):
    result = client.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
    value = result.get("result", {}).get("value")
    if value is None and "exceptionDetails" in result:
        raise RuntimeError(result["exceptionDetails"])
    return value


def read_tasks(client):
    expression = f"""
    JSON.stringify(Array.from(document.querySelectorAll('{TASK_SEL}')).map((e, i) => {{
      const name = e.querySelector('div[class*="RandomTask_name"]')?.innerText.trim() || '';
      const progress = (e.innerText.match(/进度: [^\\n]*/) || [''])[0];
      const buttons = Array.from(e.querySelectorAll('button')).map(b => ({{
        text: (b.innerText || '').trim(),
        aria: b.querySelector('svg')?.getAttribute('aria-label') || ''
      }}));
      return {{i, name, progress, buttons, inReset: buttons.some(b => b.text === '返回')}};
    }}))
    """
    return json.loads(ev(client, expression))


def ensure_panel(client):
    expression = """
    (() => {
      if (document.querySelector('[class*="TasksPanel_taskBoard"]')) return 'open';
      const n = Array.from(document.querySelectorAll('span')).find(
        e => (e.textContent || '').trim() === '任务' && String(e.className).includes('NavigationBar_label')
      );
      if (n) n.closest('div').click();
      return n ? 'clicked' : 'missing';
    })()
    """
    state = ev(client, expression)
    time.sleep(1.5)
    return state


def click_any(client, element_expression, tag):
    """用真实鼠标点击任意元素（不滚动，避免面板重排导致坐标失效）。"""
    expression = """
    (() => {
      const e = (%s);
      if (!e) return null;
      const r = e.getBoundingClientRect();
      return {x: r.left + r.width / 2, y: r.top + r.height / 2,
              text: (e.innerText || e.textContent || '').trim().slice(0, 40)};
    })()
    """ % element_expression
    point = ev(client, expression)
    if not point:
        return False
    # 视口外的按钮点了也没用，交给调用方滚动后再来
    view = ev(client, "({w: innerWidth, h: innerHeight})")
    if point["x"] < 0 or point["x"] > view["w"] or point["y"] < 0 or point["y"] > view["h"]:
        return False
    client.call("Input.dispatchMouseEvent", {
        "type": "mouseMoved", "x": point["x"], "y": point["y"],
        "button": "none", "buttons": 0,
    })
    time.sleep(0.1)
    for event_type in ("mousePressed", "mouseReleased"):
        client.call("Input.dispatchMouseEvent", {
            "type": event_type, "x": point["x"], "y": point["y"],
            "button": "left", "buttons": 1 if event_type == "mousePressed" else 0,
            "clickCount": 1,
        })
        time.sleep(0.08)
    return True


def read_unread(client, log):
    """把「你有 N 个未读任务」读进任务栏；必须用真实鼠标，JS click 无效。"""
    unread_expression = """
    Array.from(document.querySelectorAll('button')).find(
      x => x.textContent.trim() === '读取' && x.closest('[class*="unreadTasks"]')
    )
    """
    before = ev(client, "document.querySelectorAll('" + TASK_SEL + "').length")
    if not click_any(client, unread_expression, "read-unread"):
        return log
    time.sleep(2.0)
    after = ev(client, "document.querySelectorAll('" + TASK_SEL + "').length")
    log.append({"action": "read-unread", "tasks_before": before, "tasks_after": after})
    return log


def click_button(client, index, matcher, tag):
    elem_expression = f"""
    Array.from(document.querySelectorAll('{TASK_SEL}')[{index}]?.querySelectorAll('button') || []).find({matcher})
    """
    # 先按当前位置点；面板滚动会让元素瞬时移动，所以不在同一次 evaluate 里滚动
    if click_any(client, elem_expression, tag):
        return True
    # 按钮不在视口内时，滚动任务面板后再取一次坐标
    scroll_expression = f"""
    (() => {{
      const e = document.querySelectorAll('{TASK_SEL}')[{index}];
      if (!e) return false;
      e.scrollIntoView({{block: 'center'}});
      return true;
    }})()
    """
    if not ev(client, scroll_expression):
        return False
    time.sleep(0.5)
    return click_any(client, elem_expression, tag)


def claim_completed(client, log):
    """领取所有 100% 完成任务；小紫牛礼物不在此列。"""
    for _ in range(20):
        tasks = read_tasks(client)
        target = None
        for task in tasks:
            match = re.search(r"(\d+)\s*/\s*(\d+)", task["progress"])
            if match and match.group(1) == match.group(2) and any(
                b["text"] == "领取奖励" for b in task["buttons"]
            ):
                target = task
                break
        if not target:
            break
        clicked = click_button(client, target["i"], "b => b.innerText.trim() === '领取奖励'", f"claim-{target['i']}")
        if not clicked:
            time.sleep(0.4)
            clicked = click_button(client, target["i"], "b => b.innerText.trim() === '领取奖励'", f"claim-retry-{target['i']}")
        if not clicked:
            break
        time.sleep(1.0)
        still = [t for t in read_tasks(client) if t["i"] == target["i"]]
        if still and any(b["text"] == "领取奖励" for b in still[0]["buttons"]):
            log.append({"action": "claim-failed", "name": target["name"]})
            break
        log.append({"action": "claim", "name": target["name"]})
    return log


def choose_price_button(buttons):
    for b in buttons:
        if "免费" in b["text"]:
            return b["text"]
    prices = []
    for b in buttons:
        match = re.search(r"支付\s*(\d+)", b["text"])
        if match:
            value = int(match.group(1))
            if value != 1:  # skip Moocow token payment
                prices.append((value, b["text"]))
    if not prices:
        return None
    prices.sort()
    return prices[0][1] if prices[0][0] <= 20000 else None


def discard(client, index, tag):
    click_button(client, index, "b => b.innerText.trim() === '返回'", f"back-{tag}")
    time.sleep(0.5)
    click_button(client, index, "b => b.getAttribute('aria') === 'remove' || b.querySelector('svg')?.getAttribute('aria-label') === 'remove'", f"trash-{tag}")
    time.sleep(0.5)
    click_button(client, index, "b => b.innerText.includes('确认放弃')", f"confirm-{tag}")
    time.sleep(0.8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--targets", required=True, help="Comma-separated target monster names")
    args = parser.parse_args()

    targets = [t.strip() for t in args.targets.split(",") if t.strip()]
    page = pick_page(args.port)
    client = CDP(page["webSocketDebuggerUrl"])
    log = []
    try:
        ensure_panel(client)
        read_unread(client, log)
        claim_completed(client, log)
        tasks = read_tasks(client)
        for index in range(len(tasks) - 1, -1, -1):
            current = read_tasks(client)
            if index >= len(current):
                continue
            task = current[index]
            if task["inReset"]:
                click_button(client, index, "b => b.innerText.trim() === '返回'", f"reset-exit-{index}")
                time.sleep(0.4)
                task = read_tasks(client)[index]
            if any(t in task["name"] for t in targets):
                log.append({"index": index, "name": task["name"], "action": "keep-target"})
                continue

            original_name = task["name"]
            click_button(client, index, "b => b.innerText.trim() === '重置'", f"reset-{index}")
            time.sleep(1.0)
            attempts = []
            aborted = False
            for attempt in range(3):
                cur = read_tasks(client)
                if index >= len(cur):
                    # 页面重连/任务被删导致列表变短，放弃本条
                    log.append({"index": index, "from": original_name, "action": "skip-index-out-of-range"})
                    aborted = True
                    break
                state = cur[index]
                name = state["name"]
                if any(t in name for t in targets):
                    if state["inReset"]:
                        click_button(client, index, "b => b.innerText.trim() === '返回'", f"exit-{index}")
                        time.sleep(0.4)
                    log.append({"index": index, "from": original_name, "to": name, "action": "keep-target", "attempt": attempt + 1})
                    break
                price = choose_price_button(state["buttons"])
                attempts.append({"attempt": attempt + 1, "name": name, "price": price})
                if not price:
                    discard(client, index, f"discard-{index}")
                    log.append({"index": index, "from": original_name, "to": name, "action": "discard", "reason": "over-budget", "attempts": attempts})
                    break
                click_button(client, index, f"b => b.innerText.includes({json.dumps(price)})", f"pay-{index}-{attempt}")
                # 放慢节奏，避免短时间大量重置请求触发服务端重连
                time.sleep(8.0)
            else:
                cur = read_tasks(client)
                if index >= len(cur):
                    log.append({"index": index, "from": original_name, "action": "skip-index-out-of-range"})
                    continue
                state = cur[index]
                discard(client, index, f"discard2-{index}")
                log.append({"index": index, "from": original_name, "to": state["name"], "action": "discard", "reason": "no-target-after-3", "attempts": attempts})

        final = read_tasks(client)
        print(json.dumps({"log": log, "final": final}, ensure_ascii=False, indent=2))
    finally:
        client.close()


if __name__ == "__main__":
    main()
