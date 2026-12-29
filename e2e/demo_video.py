"""Records the demo of the running application for the final-exam video.

Scenes (narrated in Turkish by the student, see docs/Video_Narration_TR.md):
  1  Dashboard of the running app, alert panel of the new module (TC-13)
  2  Request 5: repair before acceptance rejected (TC-05), accept -> alert disappears (TC-14), start repair
  3  Alert rules: threshold 0 and 31 rejected, 30 accepted -> alert panel disappears (TC-15, TC-17)
  4  Request 1: coordinator cannot be assigned as technician, technician accepted (TC-03)
  5  Technician work list (TC-08)
Each scene starts with a coloured 12 px marker in the bottom-right corner so the
editor can cut the recording into scenes and fit each one to the narration.
Usage: python e2e/demo_video.py <base_url> <out_dir>
"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from init_db import init_db  # noqa: E402

CURSOR_JS = r"""
(() => {
  const svg = "data:image/svg+xml;utf8," + encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 26 26">' +
    '<path d="M3 2 L3 21 L8 16.5 L11.5 24 L15 22.5 L11.5 15 L18.5 15 Z" fill="black" stroke="white" stroke-width="1.6" stroke-linejoin="round"/></svg>');
  function install() {
    if (document.getElementById('__demo_cursor')) return;
    const c = document.createElement('div');
    c.id = '__demo_cursor';
    c.style.cssText = 'position:fixed;width:26px;height:26px;z-index:2147483647;pointer-events:none;' +
      'background:url("' + svg + '") no-repeat;left:0;top:0;transform:translate(-3px,-2px)';
    const x = parseFloat(sessionStorage.getItem('__mx') || '640'), y = parseFloat(sessionStorage.getItem('__my') || '360');
    c.style.left = x + 'px'; c.style.top = y + 'px';
    document.documentElement.appendChild(c);
    document.addEventListener('mousemove', e => {
      c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px';
      sessionStorage.setItem('__mx', e.clientX); sessionStorage.setItem('__my', e.clientY);
    }, true);
    document.addEventListener('mousedown', e => {
      const r = document.createElement('div');
      r.style.cssText = 'position:fixed;left:' + (e.clientX - 18) + 'px;top:' + (e.clientY - 18) + 'px;width:36px;height:36px;' +
        'border-radius:50%;background:rgba(255,193,7,.55);z-index:2147483646;pointer-events:none;transition:all .45s ease-out';
      document.documentElement.appendChild(r);
      requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; });
      setTimeout(() => r.remove(), 600);
    }, true);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install); else install();
})();
"""

LABEL_JS = r"""
(text) => {
  let b = document.getElementById('__demo_label');
  if (!b) {
    b = document.createElement('div'); b.id = '__demo_label';
    b.style.cssText = 'position:fixed;right:16px;bottom:22px;z-index:2147483645;background:#1d2430;color:#fff;' +
      'border-radius:6px;padding:8px 14px;font:600 16px Segoe UI,Arial,sans-serif;box-shadow:0 3px 10px rgba(0,0,0,.3)';
    document.documentElement.appendChild(b);
  }
  b.textContent = text;
}
"""


class Demo:
    def __init__(self, page, base):
        self.page, self.base = page, base
        self.t0 = None
        self.label_text = ""
        self.marks = []
        page.on("load", lambda _p: self._relabel())

    def _relabel(self):
        if self.label_text:
            try:
                self.page.evaluate(LABEL_JS, self.label_text)
            except Exception:
                pass

    def label(self, text):
        self.label_text = text
        self._relabel()

    def begin(self, n, label):
        self.t0 = time.monotonic()
        self.marks.append({"scene": n, "wall": self.t0})
        self.label(label)
        self.page.evaluate("""(n) => {
            const m = document.createElement('div');
            m.style.cssText = 'position:fixed;right:0;bottom:0;width:12px;height:12px;z-index:2147483647;background:rgb(255,0,' + (n * 20) + ')';
            document.documentElement.appendChild(m);
            setTimeout(() => m.remove(), 600);
        }""", n)

    def at(self, t):
        delay = self.t0 + t - time.monotonic()
        if delay > 0:
            time.sleep(delay)

    def move(self, selector, steps=22):
        loc = self.page.locator(selector).first
        loc.scroll_into_view_if_needed()
        box = loc.bounding_box()
        if box:
            self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=steps)
        return box

    def click(self, selector):
        box = self.move(selector)
        time.sleep(0.3)
        self.page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.wait_for_load_state("networkidle")

    def type(self, selector, text):
        self.move(selector)
        time.sleep(0.2)
        self.page.locator(selector).first.click(click_count=3)
        self.page.keyboard.type(text, delay=90)

    def act_as(self, employee_id):
        self.move("[data-testid=actor]")
        time.sleep(0.4)
        with self.page.expect_navigation():
            self.page.select_option("[data-testid=actor]", str(employee_id))
        self.page.wait_for_load_state("networkidle")

    def goto(self, path):
        self.page.goto(self.base + path)
        self.page.wait_for_load_state("networkidle")


def run(base, out):
    os.makedirs(out, exist_ok=True)
    init_db()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=out,
                                  record_video_size={"width": 1280, "height": 720})
        ctx.add_init_script(CURSOR_JS)
        page = ctx.new_page()
        d = Demo(page, base)
        d.goto("/")
        d.act_as(1)
        time.sleep(1.0)
        start_wall = time.monotonic()

        # Scene 1 - running app and the new module's alert panel (TC-13)
        d.begin(1, "Running application – TC-13")
        d.at(1.5); d.move("[data-testid=counts]")
        d.at(4.0); d.move("[data-testid=alerts] h2")
        d.at(7.0); d.move("[data-testid=alert-QUOTE_PENDING_TOO_LONG-5]")
        d.at(10.5); d.move("[data-testid=alert-REPAIR_TOO_LONG-9]")
        d.at(14.0); d.move("[data-testid=nav-alerts]")
        d.at(18.0)

        # Scene 2 - TC-05 and TC-14 on request 5
        d.begin(2, "TC-05 / TC-14 – request 5")
        d.click("[data-testid=alert-QUOTE_PENDING_TOO_LONG-5] a")
        d.at(2.5); d.act_as(3)
        d.at(5.0); d.move("[data-testid=request-alert]")
        d.at(8.0); d.click("[data-testid=start-btn]")
        d.at(10.0); d.move("[data-testid=flash-error]")
        d.at(15.0); d.click("[data-testid=decide-form] button[value=ACCEPTED]")
        d.at(18.0); d.move("[data-testid=alert-badge]")
        d.at(21.0); d.click("[data-testid=start-btn]")
        d.at(23.5); d.move("[data-testid=status]")
        d.at(27.0); d.move("[data-testid=alerts] h2")
        d.at(31.0)

        # Scene 3 - TC-15 and TC-17 on the alert rules page
        d.begin(3, "TC-15 / TC-17 – alert rules")
        d.act_as(1)
        d.at(1.5); d.click("[data-testid=nav-alerts]")
        d.at(4.5); d.type("[data-testid=form-QUOTE_PENDING_TOO_LONG] input[name=threshold_days]", "0")
        d.at(6.0); d.click("[data-testid=form-QUOTE_PENDING_TOO_LONG] button")
        d.at(8.0); d.move("[data-testid=flash-error]")
        d.at(11.5); d.type("[data-testid=form-QUOTE_PENDING_TOO_LONG] input[name=threshold_days]", "31")
        d.at(13.0); d.click("[data-testid=form-QUOTE_PENDING_TOO_LONG] button")
        d.at(15.0); d.move("[data-testid=threshold-QUOTE_PENDING_TOO_LONG]")
        d.at(18.0); d.type("[data-testid=form-QUOTE_PENDING_TOO_LONG] input[name=threshold_days]", "30")
        d.at(19.5); d.click("[data-testid=form-QUOTE_PENDING_TOO_LONG] button")
        d.at(21.5); d.type("[data-testid=form-REPAIR_TOO_LONG] input[name=threshold_days]", "30")
        d.at(23.0); d.click("[data-testid=form-REPAIR_TOO_LONG] button")
        d.at(25.0); d.move("[data-testid=alert-count]")
        d.at(28.0); d.click("[data-testid=nav-alerts]")
        d.at(31.0)

        # Scene 4 - TC-03 on request 1
        d.begin(4, "TC-03 – request 1")
        d.goto("/requests/1")
        d.at(2.5); d.move("[data-testid=assign-form] select")
        d.at(4.0); d.page.select_option("[data-testid=assign-form] select", "2")
        d.at(6.0); d.click("[data-testid=assign-form] button")
        d.at(8.0); d.move("[data-testid=flash-error]")
        d.at(12.5); d.page.select_option("[data-testid=assign-form] select", "4")
        d.move("[data-testid=assign-form] select")
        d.at(14.5); d.click("[data-testid=assign-form] button")
        d.at(16.5); d.move("[data-testid=status]")
        d.at(21.0)

        # Scene 5 - technician work list (TC-08)
        d.begin(5, "TC-08 – technician work list")
        d.goto("/technicians/3/open")
        d.at(3.0); d.move("[data-testid=open-list]")
        d.at(7.0); d.move("[data-testid=open-count]")
        d.at(12.0)
        d.page.evaluate("() => { const m = document.createElement('div'); m.style.cssText = 'position:fixed;right:0;bottom:0;width:12px;height:12px;z-index:2147483647;background:rgb(255,0,240)'; document.documentElement.appendChild(m); }")
        time.sleep(1.0)
        video = page.video
        ctx.close()
        browser.close()
        path = video.path()
    marks = [{"scene": m["scene"], "t": round(m["wall"] - start_wall, 3)} for m in d.marks]
    with open(os.path.join(out, "marks.json"), "w") as fh:
        json.dump({"video": os.path.basename(path), "marks": marks}, fh, indent=2)
    init_db()
    print("recorded", path, marks)


if __name__ == "__main__":
    run(sys.argv[1].rstrip("/"), sys.argv[2])
