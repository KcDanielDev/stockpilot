"""Command-line interface."""
import argparse

from .analyzer import analyze_inventory
from .io import load_products, load_sales, write_report


def main() -> None:
    parser = argparse.ArgumentParser(prog="stockpilot", description="Inventory analysis and reorder planning")
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze", help="forecast demand and generate stock report")
    analyze.add_argument("--sales", required=True)
    analyze.add_argument("--products", required=True)
    analyze.add_argument("--output", default="inventory_report.csv")
    analyze.add_argument("--window", type=int, default=7)
    args = parser.parse_args()
    if args.command == "analyze":
        results = analyze_inventory(load_products(args.products), load_sales(args.sales), args.window)
        write_report(results, args.output)
        print(f"Analyzed {len(results)} products. Report saved to {args.output}")
        for item in results:
            print(f"{item.sku:12} {item.risk_status:9} stock={item.current_stock:<5} order={item.recommended_order_qty}")

if __name__ == "__main__":
    main()
