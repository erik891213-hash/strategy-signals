#!/usr/bin/env python3
"""
範例：下載策略訊號 → 依「自己的資金」算出今天要掛的單 → 交給「自己的券商」下單。

預設是演練模式（只印出要掛的單，不送出任何委託）。要真的下單，請自己實作 MyBroker，
並把券商金鑰放在自己的環境變數或金鑰管理工具裡（不要寫進程式碼、不要上傳 Git、不要交給別人）。

用法：
  python signal_client.py                       # 用預設資金 1,000,000、20 格，演練
  python signal_client.py --capital 3000000 --slots 30
  python signal_client.py --date 2026-12-02     # 看某一天的訊號（存檔）

只用 Python 標準函式庫，不需要安裝任何套件。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

BASE = "https://erik891213-hash.github.io/strategy-signals/v1"
TPE = timezone(timedelta(hours=8))


def fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "signal-client-example"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


class MyBroker:
    """把這裡換成你自己的券商 API（每家券商的委託種類、零股、改單支援都不同，請看券商官方文件）。"""

    def __init__(self, dry_run: bool = True):
        self.dry_run = dry_run

    def place_limit_order(self, code: str, side: str, shares: int, price: float, session: str, client_order_id: str):
        if self.dry_run:
            print(f"  [演練] {side} {code} {shares:,} 股 限價 {price} （{session}）id={client_order_id}")
            return
        raise NotImplementedError("請實作自己的券商下單；送單逾時請先查詢委託狀態，不要直接重送")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", default="buyback_drift")
    ap.add_argument("--capital", type=float, default=1_000_000, help="自己這個策略要用的總資金")
    ap.add_argument("--slots", type=int, default=20, help="自己要分幾格")
    ap.add_argument("--date", help="YYYY-MM-DD；不填就用最新訊號")
    ap.add_argument("--live", action="store_true", help="真的送單（需先實作 MyBroker）")
    a = ap.parse_args()

    url = f"{BASE}/{a.strategy}/" + (f"signals/{a.date}.json" if a.date else "latest.json")
    sig = fetch(url)
    today = datetime.now(TPE).date().isoformat()
    print(f"策略：{sig['strategy']['name']}（規則版本 {sig['strategy']['rules_version']}）")
    print(f"訊號日：{sig['trading_date']}　產生時間：{sig['generated_at']}　狀態：{sig['status']}")
    if sig["status"] != "ready":
        print("訊號還沒準備好：", sig.get("note", ""))
        return 1
    if not a.date and sig["trading_date"] != today:
        print(f"⚠ 最新訊號是 {sig['trading_date']}，不是今天（{today}），不要用舊訊號下單。")
        return 1

    broker = MyBroker(dry_run=not a.live)
    per_slot = a.capital / a.slots
    print(f"\n每格 {per_slot:,.0f} 元。今天的進場訊號 {len(sig['entries'])} 件：")
    for e in sig["entries"]:
        px = e["order_hint"]["price"]
        if not px:
            print(f"  {e['code']} {e['name']}：沒有參考價，略過")
            continue
        shares = int(per_slot // px)            # 以漲停價估算股數（保守）
        lots, odd = divmod(shares, 1000)
        print(f"- {e['code']} {e['name']}（{e['market']}，{e['event']['purpose']}）"
              f" 預定 {e['exit_rules']['planned_exit_date']} 收盤出場")
        if lots:
            broker.place_limit_order(e["code"], "買", lots * 1000, px, "整股・開盤集合競價",
                                     f"{a.strategy}-{sig['trading_date']}-{e['code']}-B")
        if odd:
            print(f"    零股 {odd} 股不能參加開盤集合競價，要在盤中零股時段另外處理（成交價會不同）")
    print("\n出場：依 exit_rules，用你自己的進場價計算停損，持有到 planned_exit_date 收盤賣出。")
    print("模型組合（策略驗證用）今天要賣：",
          "、".join(f"{x['name']}（{x['reason']}）" for x in sig["model_portfolio"]["exits"]) or "無")
    print("\n" + sig["disclaimer"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
