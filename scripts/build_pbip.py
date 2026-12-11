# -*- coding: utf-8 -*-
"""
Generate the fahsion_analysis PBIP project (TMDL semantic model + PBIR report)
from the spec in Fashion_Analysis_Master_Agent_Instruction_v1.0.md (v1.1) and
instruction dashboard.md.  CSV files in Data/ are only READ by Power Query.

Usage:  py -I scripts/build_pbip.py <project_root>
"""
import json, os, re, shutil, sys, uuid

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
DATA_DIR = os.path.join(ROOT, "Data") + "\\"
PBI = os.path.join(ROOT, "powerBI_model")
SM = os.path.join(PBI, "fahsion_analysis.SemanticModel", "definition")
RP = os.path.join(PBI, "fahsion_analysis.Report")
RD = os.path.join(RP, "definition")

NAVY, CYAN, GREEN, RED, AMBER, GREY = "#1B365D", "#2E8BC0", "#2E7D32", "#D32F2F", "#F2A541", "#5C6B7A"
BG, CARD, BORDER, TEXT = "#F4F6F9", "#FFFFFF", "#E3E8EF", "#1F2937"


def tag():
    return str(uuid.uuid4())


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def wjson(path, obj):
    write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


# =====================================================================================
#  SEMANTIC MODEL (TMDL)
# =====================================================================================
def q(name):
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'" + name.replace("'", "''") + "'"


def indent(code, n):
    return "\n".join(("\t" * n + ln) if ln.strip() else "" for ln in code.strip("\n").splitlines())


class Col:
    """kind: 'm' (source column), 'calc' (DAX calculated column), 'ct' (calculated-table column)"""

    def __init__(self, name, dtype, kind="m", expr=None, fmt=None, hidden=False, summ="none",
                 sort_by=None, key=False, folder=None):
        self.__dict__.update(locals())

    def tmdl(self):
        if self.kind == "calc":
            out = [f"\tcolumn {q(self.name)} =", indent(self.expr, 3)]
        else:
            out = [f"\tcolumn {q(self.name)}"]
        out.append(f"\t\tdataType: {self.dtype}")
        if self.key:
            out.append("\t\tisKey")
        if self.hidden:
            out.append("\t\tisHidden")
        if self.fmt:
            out.append(f"\t\tformatString: {self.fmt}")
        if self.folder:
            out.append(f"\t\tdisplayFolder: {self.folder}")
        out.append(f"\t\tlineageTag: {tag()}")
        out.append(f"\t\tsummarizeBy: {self.summ}")
        if self.kind == "m":
            out.append(f"\t\tsourceColumn: {self.name}")
        elif self.kind == "ct":
            out.append("\t\tisNameInferred")
            out.append(f"\t\tsourceColumn: [{self.name}]")
        if self.sort_by:
            out.append(f"\t\tsortByColumn: {q(self.sort_by)}")
        out.append("")
        out.append("\t\tannotation SummarizationSetBy = Automatic")
        return "\n".join(out)


def table_tmdl(name, cols, partition_kind, source, hidden=False, data_category=None, measures=""):
    out = [f"table {q(name)}"]
    if hidden:
        out.append("\tisHidden")
    if data_category:
        out.append(f"\tdataCategory: {data_category}")
    out.append(f"\tlineageTag: {tag()}")
    out.append("")
    if measures:
        out.append(measures)
    for c in cols:
        out.append(c.tmdl())
        out.append("")
    out.append(f"\tpartition {q(name)} = {partition_kind}")
    out.append("\t\tmode: import")
    out.append("\t\tsource =")
    out.append(indent(source, 4))
    out.append("")
    if partition_kind == "m":
        out.append("\tannotation PBI_ResultType = Table")
        out.append("")
    return "\n".join(out)


def csv_m(file, select, types, renames, pre_null=None, extra=None):
    """Build the standard Power Query for one CSV. types: list of (src_col, mtype)."""
    sel = ", ".join(f'"{c}"' for c in select)
    typ = ", ".join(f'{{"{c}", {t}}}' for c, t in types)
    steps = [
        f'Source = Csv.Document(File.Contents(prm_data_directory & "{file}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv])',
        "Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true])",
        f"Selected = Table.SelectColumns(Promoted, {{{sel}}})",
    ]
    prev = "Selected"
    if pre_null:
        nl = ", ".join(f'"{c}"' for c in pre_null)
        steps.append(f'BlankToNull = Table.ReplaceValue({prev}, "", null, Replacer.ReplaceValue, {{{nl}}})')
        prev = "BlankToNull"
    steps.append(f'Typed = Table.TransformColumnTypes({prev}, {{{typ}}}, "en-US")')
    prev = "Typed"
    if renames:
        rn = ", ".join(f'{{"{a}", "{b}"}}' for a, b in renames)
        steps.append(f"Renamed = Table.RenameColumns({prev}, {{{rn}}})")
        prev = "Renamed"
    for s in (extra or []):
        s = s.replace("{prev}", prev)
        steps.append(s)
        prev = s.split("=", 1)[0].strip()
    body = ",\n    ".join(steps)
    return f"let\n    {body}\nin\n    {prev}"


TABLES = {}   # name -> tmdl text
I64, NUM, TXT, DT, LOG = "Int64.Type", "type number", "type text", "type date", "type logical"

# ---------- md_geography ----------
TABLES["md_geography"] = table_tmdl("md_geography", [
    Col("geography_zip_id", "string", key=True),
    Col("geography_city", "string"), Col("geography_region", "string"), Col("geography_district", "string"),
], "m", csv_m("geography.csv", ["zip", "city", "region", "district"],
              [("zip", TXT), ("city", TXT), ("region", TXT), ("district", TXT)],
              [("zip", "geography_zip_id"), ("city", "geography_city"), ("region", "geography_region"), ("district", "geography_district")]))

# ---------- md_customer ----------
TABLES["md_customer"] = table_tmdl("md_customer", [
    Col("customer_id", "int64", key=True),
    Col("geography_zip_id", "string"),
    Col("customer_signup_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("customer_gender", "string"), Col("customer_age_group", "string"),
    Col("acquisition_channel_id", "string"),
    Col("customer_first_order_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("customer_order_count", "int64", fmt="#,0", summ="sum"),
    Col("customer_cohort_year", "int64", fmt="0"),
    Col("customer_order_bucket", "string", sort_by="customer_order_bucket_sort"),
    Col("customer_order_bucket_sort", "int64", hidden=True),
], "m", csv_m("customers.csv", ["customer_id", "zip", "signup_date", "gender", "age_group", "acquisition_channel"],
              [("customer_id", I64), ("zip", TXT), ("signup_date", DT), ("gender", TXT), ("age_group", TXT), ("acquisition_channel", TXT)],
              [("zip", "geography_zip_id"), ("signup_date", "customer_signup_date"), ("gender", "customer_gender"),
               ("age_group", "customer_age_group"), ("acquisition_channel", "acquisition_channel_id")],
              extra=[
                  'Joined = Table.NestedJoin({prev}, {"customer_id"}, qry_customer_order_stats, {"customer_id"}, "stats", JoinKind.LeftOuter)',
                  'Expanded = Table.ExpandTableColumn({prev}, "stats", {"customer_first_order_date", "customer_order_count"})',
                  'ZeroFill = Table.ReplaceValue({prev}, null, 0, Replacer.ReplaceValue, {"customer_order_count"})',
                  'WithCohort = Table.AddColumn({prev}, "customer_cohort_year", each if [customer_first_order_date] = null then null else Date.Year([customer_first_order_date]), Int64.Type)',
                  'WithBucketSort = Table.AddColumn({prev}, "customer_order_bucket_sort", each let n = [customer_order_count] in if n = 0 then 0 else if n = 1 then 1 else if n = 2 then 2 else if n <= 5 then 3 else if n <= 10 then 4 else if n <= 20 then 5 else 6, Int64.Type)',
                  'WithBucket = Table.AddColumn({prev}, "customer_order_bucket", each {"0 đơn", "1 đơn", "2 đơn", "3-5 đơn", "6-10 đơn", "11-20 đơn", "21+ đơn"}{[customer_order_bucket_sort]}, type text)',
                  'Typed2 = Table.TransformColumnTypes({prev}, {{"customer_first_order_date", type date}, {"customer_order_count", Int64.Type}})',
              ]))

# ---------- md_product (+ lifetime ranks for Pareto / Top-Bottom SKU) ----------
_elig_lines = "FILTER(RELATEDTABLE('txn_sales_order_line'), RELATED('txn_sales_order'[revenue_eligible_flag]))"
TABLES["md_product"] = table_tmdl("md_product", [
    Col("product_id", "int64", key=True),
    Col("product_name", "string"), Col("product_sku_label", "string"),
    Col("product_category", "string"), Col("product_segment", "string"),
    Col("product_size", "string", sort_by="product_size_sort"), Col("product_size_sort", "int64", hidden=True),
    Col("product_color", "string"),
    Col("product_unit_price", "double", fmt="#,0.00"), Col("product_unit_cost", "double", fmt="#,0.00"),
    Col("product_lifetime_net_revenue", "double", kind="calc", fmt="#,0.00", hidden=True, expr=f"""
VAR _Lines = {_elig_lines}
RETURN
    SUMX(_Lines, 'txn_sales_order_line'[sales_order_quantity] * 'txn_sales_order_line'[unit_price] - 'txn_sales_order_line'[discount_line_amount])
        - SUMX(RELATEDTABLE('txn_return'), 'txn_return'[return_refund_amount])"""),
    Col("product_lifetime_gross_profit", "double", kind="calc", fmt="#,0.00", hidden=True, expr=f"""
VAR _Lines = {_elig_lines}
RETURN
    'md_product'[product_lifetime_net_revenue]
        - SUMX(_Lines, 'txn_sales_order_line'[sales_order_quantity]) * 'md_product'[product_unit_cost]"""),
    Col("product_has_eligible_sales", "boolean", kind="calc", hidden=True,
        expr=f"NOT ISEMPTY({_elig_lines})"),
    Col("product_revenue_rank", "int64", kind="calc", hidden=True, expr="""
-- Unique rank (ties broken by product_id) among SKUs that have eligible sales; never-sold SKUs stay blank
VAR _Rev = 'md_product'[product_lifetime_net_revenue]
VAR _Id = 'md_product'[product_id]
RETURN
    IF(
        'md_product'[product_has_eligible_sales],
        COUNTROWS(
            FILTER(
                ALL('md_product'),
                'md_product'[product_has_eligible_sales]
                    && ('md_product'[product_lifetime_net_revenue] > _Rev
                        || ('md_product'[product_lifetime_net_revenue] = _Rev && 'md_product'[product_id] < _Id))
            )
        ) + 1
    )"""),
    Col("product_gp_rank_desc", "int64", kind="calc", hidden=True,
        expr="RANKX(ALL('md_product'), 'md_product'[product_lifetime_gross_profit], , DESC, Skip)"),
    Col("product_gp_rank_asc", "int64", kind="calc", hidden=True,
        expr="RANKX(ALL('md_product'), 'md_product'[product_lifetime_gross_profit], , ASC, Skip)"),
    Col("product_pareto_bucket", "int64", kind="calc", fmt="0", expr="""
-- 5% buckets (5 -> 100) of the SKUs that were actually sold
VAR _SoldSkus = COUNTROWS(FILTER(ALL('md_product'), 'md_product'[product_has_eligible_sales]))
RETURN
    IF(NOT ISBLANK('md_product'[product_revenue_rank]), INT(ROUNDUP(DIVIDE('md_product'[product_revenue_rank] * 20, _SoldSkus), 0) * 5))"""),
], "m", csv_m("products.csv", ["product_id", "product_name", "category", "segment", "size", "color", "price", "cogs"],
              [("product_id", I64), ("product_name", TXT), ("category", TXT), ("segment", TXT), ("size", TXT),
               ("color", TXT), ("price", NUM), ("cogs", NUM)],
              [("category", "product_category"), ("segment", "product_segment"), ("size", "product_size"),
               ("color", "product_color"), ("price", "product_unit_price"), ("cogs", "product_unit_cost")],
              extra=['WithSizeSort = Table.AddColumn({prev}, "product_size_sort", each List.PositionOf({"S", "M", "L", "XL"}, [product_size]) + 1, Int64.Type)',
                     'WithLabel = Table.AddColumn({prev}, "product_sku_label", each "#" & Text.From([product_id]) & " " & [product_name] & " (" & [product_size] & ", " & [product_color] & ")", type text)']))

# ---------- md_promotion ----------
TABLES["md_promotion"] = table_tmdl("md_promotion", [
    Col("promotion_id", "string", key=True), Col("promotion_name", "string"), Col("promotion_type", "string"),
    Col("promotion_discount_value", "double", fmt="#,0.00"),
    Col("promotion_start_date", "dateTime", fmt="yyyy-mm-dd"), Col("promotion_end_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("promotion_applicable_category", "string"), Col("promotion_channel", "string"),
    Col("promotion_stackable_flag", "boolean"), Col("promotion_min_order_value", "double", fmt="#,0.00"),
], "m", csv_m("promotions.csv",
              ["promo_id", "promo_name", "promo_type", "discount_value", "start_date", "end_date", "applicable_category",
               "promo_channel", "stackable_flag", "min_order_value"],
              [("promo_id", TXT), ("promo_name", TXT), ("promo_type", TXT), ("discount_value", NUM), ("start_date", DT),
               ("end_date", DT), ("applicable_category", TXT), ("promo_channel", TXT), ("stackable_flag", I64), ("min_order_value", NUM)],
              [("promo_id", "promotion_id"), ("promo_name", "promotion_name"), ("promo_type", "promotion_type"),
               ("discount_value", "promotion_discount_value"), ("start_date", "promotion_start_date"),
               ("end_date", "promotion_end_date"), ("applicable_category", "promotion_applicable_category"),
               ("promo_channel", "promotion_channel"), ("stackable_flag", "promotion_stackable_flag"),
               ("min_order_value", "promotion_min_order_value")],
              pre_null=["applicable_category"],
              extra=['Flags = Table.TransformColumns({prev}, {{"promotion_stackable_flag", each _ = 1, type logical}})']))

# ---------- small lookup dimensions (DAX DATATABLE) ----------
TABLES["md_order_status"] = table_tmdl("md_order_status", [
    Col("order_status", "string", kind="ct", key=True, sort_by="sort_order"),
    Col("status_group", "string", kind="ct"),
    Col("revenue_eligible_flag", "boolean", kind="ct"),
    Col("sort_order", "int64", kind="ct", hidden=True),
], "calculated", """
DATATABLE(
    "order_status", STRING, "status_group", STRING, "revenue_eligible_flag", BOOLEAN, "sort_order", INTEGER,
    {
        {"delivered", "Hoàn tất / Đã xuất (Fulfilled)", TRUE, 1},
        {"shipped", "Hoàn tất / Đã xuất (Fulfilled)", TRUE, 2},
        {"returned", "Hoàn tất / Đã xuất (Fulfilled)", TRUE, 3},
        {"paid", "Đang xử lý (In Progress)", FALSE, 4},
        {"created", "Đang xử lý (In Progress)", FALSE, 5},
        {"cancelled", "Đã hủy (Cancelled)", FALSE, 6}
    }
)""")

TABLES["md_channel"] = table_tmdl("md_channel", [
    Col("channel_id", "string", kind="ct", key=True),
    Col("channel_name", "string", kind="ct", sort_by="channel_sort"),
    Col("channel_sort", "int64", kind="ct", hidden=True),
], "calculated", """
DATATABLE(
    "channel_id", STRING, "channel_name", STRING, "channel_sort", INTEGER,
    {
        {"organic_search", "Organic Search", 1},
        {"paid_search", "Paid Search", 2},
        {"social_media", "Social Media", 3},
        {"email_campaign", "Email Campaign", 4},
        {"referral", "Referral", 5},
        {"direct", "Direct", 6}
    }
)""")

TABLES["md_payment_method"] = table_tmdl("md_payment_method", [
    Col("payment_method_id", "string", kind="ct", key=True),
    Col("payment_method_name", "string", kind="ct"),
], "calculated", """
DATATABLE(
    "payment_method_id", STRING, "payment_method_name", STRING,
    {
        {"credit_card", "Thẻ tín dụng"},
        {"paypal", "PayPal"},
        {"cod", "COD"},
        {"apple_pay", "Apple Pay"},
        {"bank_transfer", "Chuyển khoản"}
    }
)""")

TABLES["md_return_reason"] = table_tmdl("md_return_reason", [
    Col("return_reason_id", "string", kind="ct", key=True),
    Col("return_reason_name", "string", kind="ct"),
], "calculated", """
DATATABLE(
    "return_reason_id", STRING, "return_reason_name", STRING,
    {
        {"wrong_size", "Sai kích cỡ (wrong_size)"},
        {"defective", "Lỗi sản phẩm (defective)"},
        {"not_as_described", "Không như mô tả (not_as_described)"},
        {"changed_mind", "Đổi ý (changed_mind)"},
        {"late_delivery", "Giao trễ (late_delivery)"}
    }
)""")

# ---------- dim_date ----------
TABLES["dim_date"] = table_tmdl("dim_date", [
    Col("date", "dateTime", kind="ct", key=True, fmt="yyyy-mm-dd"),
    Col("Year", "int64", kind="ct", fmt="0"),
    Col("Quarter", "string", kind="ct"),
    Col("Quarter No", "int64", kind="ct", hidden=True),
    Col("Month No", "int64", kind="ct", hidden=True),
    Col("Month Name", "string", kind="ct", sort_by="Month No"),
    Col("Year Month", "string", kind="ct", sort_by="Year Month No"),
    Col("Year Month No", "int64", kind="ct", hidden=True),
    Col("Month Start", "dateTime", kind="ct", fmt="yyyy-mm"),
], "calculated", """
ADDCOLUMNS(
    SELECTCOLUMNS(CALENDAR(DATE(2012, 1, 1), DATE(2024, 12, 31)), "date", [Date]),
    "Year", YEAR([date]),
    "Quarter", "Q" & QUARTER([date]),
    "Quarter No", QUARTER([date]),
    "Month No", MONTH([date]),
    "Month Name", FORMAT([date], "MMM"),
    "Year Month", FORMAT([date], "YYYY-MM"),
    "Year Month No", YEAR([date]) * 100 + MONTH([date]),
    "Month Start", DATE(YEAR([date]), MONTH([date]), 1)
)""", data_category="Time")

# ---------- txn_sales_order ----------
TABLES["txn_sales_order"] = table_tmdl("txn_sales_order", [
    Col("sales_order_id", "int64", key=True),
    Col("sales_order_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("customer_id", "int64"), Col("geography_zip_id", "string"), Col("order_status", "string"),
    Col("payment_method_id", "string"), Col("device_type", "string"), Col("sales_order_source_id", "string"),
    Col("revenue_eligible_flag", "boolean"),
    Col("customer_type", "string"),
    Col("shipment_missing_flag", "boolean", kind="calc",
        expr="'txn_sales_order'[revenue_eligible_flag] && ISEMPTY(RELATEDTABLE('txn_shipment'))"),
], "m", csv_m("orders.csv",
              ["order_id", "order_date", "customer_id", "zip", "order_status", "payment_method", "device_type", "order_source"],
              [("order_id", I64), ("order_date", DT), ("customer_id", I64), ("zip", TXT), ("order_status", TXT),
               ("payment_method", TXT), ("device_type", TXT), ("order_source", TXT)],
              [("order_id", "sales_order_id"), ("order_date", "sales_order_date"), ("zip", "geography_zip_id"),
               ("payment_method", "payment_method_id"), ("order_source", "sales_order_source_id")],
              extra=[
                  'WithEligible = Table.AddColumn({prev}, "revenue_eligible_flag", each List.Contains({"delivered", "shipped", "returned"}, [order_status]), type logical)',
                  'Joined = Table.NestedJoin({prev}, {"customer_id"}, qry_customer_order_stats, {"customer_id"}, "stats", JoinKind.LeftOuter)',
                  'Expanded = Table.ExpandTableColumn({prev}, "stats", {"customer_first_order_date"})',
                  'WithType = Table.AddColumn({prev}, "customer_type", each if [sales_order_date] = [customer_first_order_date] then "New" else "Returning", type text)',
                  'Result = Table.RemoveColumns({prev}, {"customer_first_order_date"})',
              ]))

# ---------- txn_sales_order_line ----------
TABLES["txn_sales_order_line"] = table_tmdl("txn_sales_order_line", [
    Col("sales_order_line_id", "int64", key=True, hidden=True),
    Col("sales_order_id", "int64"), Col("product_id", "int64"),
    Col("sales_order_quantity", "int64", fmt="#,0", summ="sum"),
    Col("unit_price", "double", fmt="#,0.00", summ="sum"),
    Col("discount_line_amount", "double", fmt="#,0.00", summ="sum"),
    Col("promotion_id", "string"), Col("secondary_promotion_id", "string"),
    Col("promotion_applied_flag", "boolean"),
    Col("promo_stack_type", "string"),
], "m", csv_m("order_items.csv",
              ["order_id", "product_id", "quantity", "unit_price", "discount_amount", "promo_id", "promo_id_2"],
              [("order_id", I64), ("product_id", I64), ("quantity", I64), ("unit_price", NUM), ("discount_amount", NUM),
               ("promo_id", TXT), ("promo_id_2", TXT)],
              [("order_id", "sales_order_id"), ("quantity", "sales_order_quantity"), ("discount_amount", "discount_line_amount"),
               ("promo_id", "promotion_id"), ("promo_id_2", "secondary_promotion_id")],
              pre_null=["promo_id", "promo_id_2"],
              extra=[
                  'Indexed = Table.AddIndexColumn({prev}, "sales_order_line_id", 1, 1, Int64.Type)',
                  'WithPromoFlag = Table.AddColumn({prev}, "promotion_applied_flag", each [promotion_id] <> null, type logical)',
                  'WithStack = Table.AddColumn({prev}, "promo_stack_type", each if [promotion_id] = null then "0. Không KM" else if [secondary_promotion_id] = null then "1. 1 KM" else "2. Xếp chồng 2 KM", type text)',
              ]))

# ---------- txn_payment ----------
TABLES["txn_payment"] = table_tmdl("txn_payment", [
    Col("sales_order_id", "int64"), Col("payment_method_id", "string"),
    Col("payment_value", "double", fmt="#,0.00", summ="sum"), Col("payment_installments", "int64", summ="sum"),
], "m", csv_m("payments.csv", ["order_id", "payment_method", "payment_value", "installments"],
              [("order_id", I64), ("payment_method", TXT), ("payment_value", NUM), ("installments", I64)],
              [("order_id", "sales_order_id"), ("payment_method", "payment_method_id"), ("installments", "payment_installments")]))

# ---------- txn_shipment ----------
TABLES["txn_shipment"] = table_tmdl("txn_shipment", [
    Col("sales_order_id", "int64"),
    Col("ship_date", "dateTime", fmt="yyyy-mm-dd"), Col("delivery_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("shipping_fee", "double", fmt="#,0.00", summ="sum"),
    Col("shipment_order_date", "dateTime", kind="calc", fmt="yyyy-mm-dd", hidden=True,
        expr="RELATED('txn_sales_order'[sales_order_date])"),
    Col("shipment_preparation_days", "int64", kind="calc", summ="sum",
        expr="DATEDIFF('txn_shipment'[shipment_order_date], 'txn_shipment'[ship_date], DAY)"),
    Col("shipment_transit_days", "int64", kind="calc", summ="sum",
        expr="DATEDIFF('txn_shipment'[ship_date], 'txn_shipment'[delivery_date], DAY)"),
], "m", csv_m("shipments.csv", ["order_id", "ship_date", "delivery_date", "shipping_fee"],
              [("order_id", I64), ("ship_date", DT), ("delivery_date", DT), ("shipping_fee", NUM)],
              [("order_id", "sales_order_id")]))

# ---------- txn_return ----------
TABLES["txn_return"] = table_tmdl("txn_return", [
    Col("return_id", "string", key=True), Col("sales_order_id", "int64"), Col("product_id", "int64"),
    Col("return_date", "dateTime", fmt="yyyy-mm-dd"), Col("return_reason_id", "string"),
    Col("return_quantity", "int64", fmt="#,0", summ="sum"),
    Col("return_refund_amount", "double", fmt="#,0.00", summ="sum"),
], "m", csv_m("returns.csv",
              ["return_id", "order_id", "product_id", "return_date", "return_reason", "return_quantity", "refund_amount"],
              [("return_id", TXT), ("order_id", I64), ("product_id", I64), ("return_date", DT), ("return_reason", TXT),
               ("return_quantity", I64), ("refund_amount", NUM)],
              [("order_id", "sales_order_id"), ("return_reason", "return_reason_id"), ("refund_amount", "return_refund_amount")]))

# ---------- txn_review ----------
TABLES["txn_review"] = table_tmdl("txn_review", [
    Col("review_id", "string", key=True), Col("sales_order_id", "int64"), Col("product_id", "int64"),
    Col("customer_id", "int64"), Col("review_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("review_rating", "int64", summ="average"), Col("review_title", "string"),
], "m", csv_m("reviews.csv", ["review_id", "order_id", "product_id", "customer_id", "review_date", "rating", "review_title"],
              [("review_id", TXT), ("order_id", I64), ("product_id", I64), ("customer_id", I64), ("review_date", DT),
               ("rating", I64), ("review_title", TXT)],
              [("order_id", "sales_order_id"), ("rating", "review_rating")]))

# ---------- txn_inventory_snapshot ----------
_inv = [("snapshot_date", "snapshot_date", DT, "dateTime"), ("product_id", "product_id", I64, "int64"),
        ("stock_on_hand", "inventory_stock_on_hand", I64, "int64"), ("units_received", "inventory_units_received", I64, "int64"),
        ("units_sold", "inventory_units_sold", I64, "int64"), ("stockout_days", "inventory_stockout_days", I64, "int64"),
        ("days_of_supply", "inventory_cover_days", NUM, "double"), ("fill_rate", "inventory_fill_rate", NUM, "double"),
        ("stockout_flag", "inventory_stockout_flag", I64, "boolean"), ("overstock_flag", "inventory_overstock_flag", I64, "boolean"),
        ("reorder_flag", "inventory_reorder_flag", I64, "boolean"), ("sell_through_rate", "inventory_sell_through_rate", NUM, "double")]
TABLES["txn_inventory_snapshot"] = table_tmdl("txn_inventory_snapshot", [
    Col(m, t, fmt=("yyyy-mm-dd" if t == "dateTime" else None),
        hidden=m in ("inventory_stockout_flag", "inventory_overstock_flag", "inventory_reorder_flag"),
        summ=("none" if m in ("snapshot_date", "product_id") or t == "boolean" else "sum"))
    for s, m, mt, t in _inv
], "m", csv_m("inventory.csv", [s for s, *_ in _inv], [(s, mt) for s, m, mt, t in _inv],
              [(s, m) for s, m, *_ in _inv if s != m],
              extra=['Flags = Table.TransformColumns({prev}, {{"inventory_stockout_flag", each _ = 1, type logical}, {"inventory_overstock_flag", each _ = 1, type logical}, {"inventory_reorder_flag", each _ = 1, type logical}})']))

# ---------- txn_web_traffic_daily ----------
TABLES["txn_web_traffic_daily"] = table_tmdl("txn_web_traffic_daily", [
    Col("web_traffic_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("web_sessions", "int64", fmt="#,0", summ="sum"), Col("web_unique_visitors", "int64", fmt="#,0", summ="sum"),
    Col("web_page_views", "int64", fmt="#,0", summ="sum"),
    Col("web_bounce_rate", "double", hidden=True),                        # OP-15: never on report
    Col("web_avg_session_duration_sec", "double", summ="average"),
    Col("web_traffic_source_id", "string", hidden=True),                  # Q19: not attributable
], "m", csv_m("web_traffic.csv", ["date", "sessions", "unique_visitors", "page_views", "bounce_rate", "avg_session_duration_sec", "traffic_source"],
              [("date", DT), ("sessions", I64), ("unique_visitors", I64), ("page_views", I64), ("bounce_rate", NUM),
               ("avg_session_duration_sec", NUM), ("traffic_source", TXT)],
              [("date", "web_traffic_date"), ("sessions", "web_sessions"), ("unique_visitors", "web_unique_visitors"),
               ("page_views", "web_page_views"), ("bounce_rate", "web_bounce_rate"),
               ("avg_session_duration_sec", "web_avg_session_duration_sec"), ("traffic_source", "web_traffic_source_id")]))

# ---------- stg_sales_daily ----------
TABLES["stg_sales_daily"] = table_tmdl("stg_sales_daily", [
    Col("sales_date", "dateTime", fmt="yyyy-mm-dd"),
    Col("Revenue", "double", fmt="#,0.00", summ="sum"), Col("COGS", "double", fmt="#,0.00", summ="sum"),
], "m", csv_m("sales.csv", ["Date", "Revenue", "COGS"], [("Date", DT), ("Revenue", NUM), ("COGS", NUM)],
              [("Date", "sales_date")]), hidden=True)

# =====================================================================================
#  MEASURES
# =====================================================================================
MEASURES = []   # (name, folder, fmt, dax)


def M(name, folder, fmt, dax):
    MEASURES.append((name, folder, fmt, dax.strip("\n")))


F1, F2, F3, F4, F5, F6, F7, F8, F9, F10 = ("01_Revenue_Profit", "02_Orders", "03_Promotions_Pricing", "04_Fulfillment_Returns",
                                           "05_Customers", "06_Reviews", "07_Inventory", "08_Web_Forecast", "09_QA_Governance", "10_Helpers_Labels")
MONEY, PCT, INT_, DEC2 = "#,0.00", "0.0%", "#,0", "#,0.00"
ELIG = "'md_order_status'[revenue_eligible_flag] = TRUE()"


def yoy(name, base, cutoff_months=-12, fn="SAMEPERIODLASTYEAR('dim_date'[date])", pp=False):
    calc = "_Cur - _Prev" if pp else "DIVIDE(_Cur - _Prev, _Prev)"
    return f"""
VAR _Cur = [{base}]
VAR _Prev = CALCULATE([{base}], {fn})
VAR _FirstPrev = EDATE(MIN('dim_date'[date]), {cutoff_months})
RETURN
    IF(ISBLANK(_Cur) || ISBLANK(_Prev) || _FirstPrev < DATE(2012, 7, 4), BLANK(), {calc})"""


# --- 01 Revenue & Profit
M("M01 Gross Sales", F1, MONEY, "SUMX('txn_sales_order_line', 'txn_sales_order_line'[sales_order_quantity] * 'txn_sales_order_line'[unit_price])")
M("M02 Discount Amount", F1, MONEY, "SUM('txn_sales_order_line'[discount_line_amount])")
M("M03 Net Sales", F1, MONEY, "[M01 Gross Sales] - [M02 Discount Amount]")
M("M03b Eligible Net Sales", F1, MONEY, f"CALCULATE([M03 Net Sales], {ELIG})")
M("M24 Refund Amount", F1, MONEY, """
-- Refunds follow line-level filters (promotion / promo type) through the (order, product) pair;
-- otherwise they are filtered through txn_sales_order and md_product relationships.
VAR _LineLevelFilter = ISCROSSFILTERED('md_promotion') || ISFILTERED('txn_sales_order_line')
RETURN
    IF(
        _LineLevelFilter,
        CALCULATE(
            SUM('txn_return'[return_refund_amount]),
            TREATAS(
                SUMMARIZE('txn_sales_order_line', 'txn_sales_order_line'[sales_order_id], 'txn_sales_order_line'[product_id]),
                'txn_return'[sales_order_id], 'txn_return'[product_id]
            )
        ),
        SUM('txn_return'[return_refund_amount])
    )""")
M("M04 Net Revenue", F1, MONEY, f"""
VAR _EligibleNetSales = CALCULATE([M03 Net Sales], {ELIG})
VAR _EligibleRefunds = CALCULATE([M24 Refund Amount], {ELIG})
RETURN
    _EligibleNetSales - _EligibleRefunds""")
_cogs_line = "SUMX('txn_sales_order_line', 'txn_sales_order_line'[sales_order_quantity] * RELATED('md_product'[product_unit_cost]))"
M("M05 COGS", F1, MONEY, f"CALCULATE(\n    {_cogs_line},\n    {ELIG}\n)")
M("M05_All COGS (All Statuses)", F1, MONEY, f"""
-- sales.csv stores COGS rounded per day -> round each day to 2 decimals (spec v1.1 / C3)
SUMX(
    VALUES('dim_date'[date]),
    ROUND(CALCULATE({_cogs_line}, ALL('md_order_status')), 2)
)""")
M("M06 Gross Profit", F1, MONEY, "[M04 Net Revenue] - [M05 COGS]")
M("M07 Gross Margin %", F1, "0.00%", "DIVIDE([M06 Gross Profit], [M04 Net Revenue])")
M("M08 Net Revenue YoY %", F1, "+0.0%;-0.0%;0.0%", yoy("M08", "M04 Net Revenue"))
M("M08b Net Revenue MoM %", F1, "+0.0%;-0.0%;0.0%", yoy("M08b", "M04 Net Revenue", -1, "DATEADD('dim_date'[date], -1, MONTH)"))
M("M07b Gross Margin YoY (pp)", F1, "+0.00%;-0.00%;0.00%", yoy("M07b", "M07 Gross Margin %", pp=True))
M("M09 Pareto Cumulative Revenue %", F1, PCT, """
VAR _Bucket = MAX('md_product'[product_pareto_bucket])
VAR _Cum =
    CALCULATE(
        [M04 Net Revenue],
        FILTER(ALLSELECTED('md_product'[product_pareto_bucket]), 'md_product'[product_pareto_bucket] <= _Bucket)
    )
VAR _Total = CALCULATE([M04 Net Revenue], ALLSELECTED('md_product'[product_pareto_bucket]))
RETURN
    DIVIDE(_Cum, _Total)""")

# --- 02 Orders
M("M10 Total Orders (All Statuses)", F2, INT_, "DISTINCTCOUNT('txn_sales_order_line'[sales_order_id])")
M("M10b Eligible Orders", F2, INT_, f"CALCULATE([M10 Total Orders (All Statuses)], {ELIG})")
M("M10c Eligible Orders YoY %", F2, "+0.0%;-0.0%;0.0%", yoy("M10c", "M10b Eligible Orders"))
M("M11 Total Units Sold", F2, INT_, "SUM('txn_sales_order_line'[sales_order_quantity])")
M("M11b Eligible Units Sold", F2, INT_, f"CALCULATE([M11 Total Units Sold], {ELIG})")
M("M12 AOV", F2, MONEY, "DIVIDE([M04 Net Revenue], [M10b Eligible Orders])")
M("M12b Gross AOV", F2, MONEY, "DIVIDE([M01 Gross Sales], [M10 Total Orders (All Statuses)])")
M("M12c AOV YoY %", F2, "+0.0%;-0.0%;0.0%", yoy("M12c", "M12 AOV"))
M("M13 UPT", F2, "0.00", "DIVIDE([M11 Total Units Sold], [M10 Total Orders (All Statuses)])")
M("M14 Cancellation Rate %", F2, "0.00%", """
-- REMOVEFILTERS keeps the rate correct when the global order-status slicer is used (spec v1.1 / C9)
VAR _Cancelled = CALCULATE([M10 Total Orders (All Statuses)], REMOVEFILTERS('md_order_status'), 'md_order_status'[order_status] = "cancelled")
VAR _Total = CALCULATE([M10 Total Orders (All Statuses)], REMOVEFILTERS('md_order_status'))
RETURN
    DIVIDE(_Cancelled, _Total)""")
M("M15 Order Return Rate %", F2, "0.00%", """
VAR _Returned = CALCULATE([M10 Total Orders (All Statuses)], REMOVEFILTERS('md_order_status'), 'md_order_status'[order_status] = "returned")
VAR _DeliveredAndReturned = CALCULATE([M10 Total Orders (All Statuses)], REMOVEFILTERS('md_order_status'), 'md_order_status'[order_status] IN {"delivered", "returned"})
RETURN
    DIVIDE(_Returned, _DeliveredAndReturned)""")
M("M15b Returned Order Share %", F2, "0.00%", """
VAR _Returned = CALCULATE([M10 Total Orders (All Statuses)], REMOVEFILTERS('md_order_status'), 'md_order_status'[order_status] = "returned")
VAR _Total = CALCULATE([M10 Total Orders (All Statuses)], REMOVEFILTERS('md_order_status'))
RETURN
    DIVIDE(_Returned, _Total)""")
M("M16 Order Status Share %", F2, "0.0%",
  "DIVIDE([M10 Total Orders (All Statuses)], CALCULATE([M10 Total Orders (All Statuses)], REMOVEFILTERS('md_order_status')))")

# --- 03 Promotions & Pricing
M("M20 Discount Rate %", F3, "0.00%", "DIVIDE([M02 Discount Amount], [M01 Gross Sales])")
M("M21 Promo Line Share %", F3, "0.00%", """
-- Periods with order lines but no promotion return 0% (not blank) so trend lines do not break
VAR _Lines = COUNTROWS('txn_sales_order_line')
VAR _PromoLines = CALCULATE(COUNTROWS('txn_sales_order_line'), 'txn_sales_order_line'[promotion_applied_flag] = TRUE())
RETURN
    IF(_Lines > 0, DIVIDE(COALESCE(_PromoLines, 0), _Lines))""")
M("M22 Price Realization %", F3, "0.00%", """
VAR _ActualGross = [M01 Gross Sales]
VAR _ListGross = SUMX('txn_sales_order_line', 'txn_sales_order_line'[sales_order_quantity] * RELATED('md_product'[product_unit_price]))
RETURN
    DIVIDE(_ActualGross, _ListGross)""")
M("M23 Promo Net Sales", F3, MONEY, "CALCULATE([M03 Net Sales], 'txn_sales_order_line'[promotion_applied_flag] = TRUE())")
M("M23b Non-Promo Net Sales", F3, MONEY, "CALCULATE([M03 Net Sales], 'txn_sales_order_line'[promotion_applied_flag] = FALSE())")

# --- 04 Fulfillment & Returns
M("M24b Return Count", F4, INT_, "COUNTROWS('txn_return')")
M("M24c Return Quantity", F4, INT_, "SUM('txn_return'[return_quantity])")
M("M25 Refund Rate %", F4, "0.00%", """
VAR _DeliveredNetSales = CALCULATE([M03 Net Sales], 'md_order_status'[order_status] IN {"delivered", "returned"})
RETURN
    DIVIDE([M24 Refund Amount], _DeliveredNetSales)""")
M("M25b Unit Return Rate %", F4, "0.00%", """
-- Item-level return rate: returned units / units in delivered + returned orders.
-- Returns are attributed to the actual returned product (txn_return -> md_product), so it is valid by Category x Size.
VAR _ReturnedUnits = CALCULATE([M24c Return Quantity], REMOVEFILTERS('md_order_status'))
VAR _DeliveredUnits = CALCULATE([M11 Total Units Sold], REMOVEFILTERS('md_order_status'), 'md_order_status'[order_status] IN {"delivered", "returned"})
RETURN
    DIVIDE(_ReturnedUnits, _DeliveredUnits)""")
_XF = "CROSSFILTER('txn_sales_order_line'[sales_order_id], 'txn_sales_order'[sales_order_id], Both)"
M("M26 Avg Preparation Time (Days)", F4, "0.00", f"""
-- CROSSFILTER lets product / promotion filters reach shipments (product -> line -> order -> shipment)
CALCULATE(AVERAGE('txn_shipment'[shipment_preparation_days]), {_XF})""")
M("M27 Avg Transit Time (Days)", F4, "0.00", f"CALCULATE(AVERAGE('txn_shipment'[shipment_transit_days]), {_XF})")
M("M28 On-Time SLA %", F4, "0.00%", f"""
CALCULATE(
    VAR _ValidShipments = COUNTROWS('txn_shipment')
    VAR _OnTime =
        COUNTROWS(FILTER('txn_shipment', 'txn_shipment'[shipment_preparation_days] + 'txn_shipment'[shipment_transit_days] <= 5))
    RETURN
        DIVIDE(_OnTime, _ValidShipments),
    {_XF}
)""")

# --- 05 Customers (customers counted through the line table so product / promotion filters apply)
_CUST = "COUNTROWS(SUMMARIZE('txn_sales_order_line', 'txn_sales_order'[customer_id]))"
M("M30 Active Customers", F5, INT_, f"""
-- Customers are counted through the line table so product / promotion filters apply (100% of orders have lines)
CALCULATE({_CUST}, {ELIG})""")
M("M31 New Customers", F5, INT_, f"""
CALCULATE(
    {_CUST},
    'txn_sales_order'[customer_type] = "New",
    {ELIG}
)""")
M("M31b Returning Customers", F5, INT_, """
-- Active customers that are not new in the period: New + Returning = Active (no double counting
-- of a customer who places the first order and a repeat order in the same period)
VAR _Active = [M30 Active Customers]
RETURN
    IF(NOT ISBLANK(_Active), _Active - [M31 New Customers])""")
M("M32 Repeat Purchase Rate %", F5, "0.00%", """
VAR _CustomersWithOrders =
    ADDCOLUMNS(
        SUMMARIZE('txn_sales_order_line', 'txn_sales_order'[customer_id]),
        "@OrderCount", CALCULATE(DISTINCTCOUNT('txn_sales_order_line'[sales_order_id]))
    )
VAR _RepeatCustomers = COUNTROWS(FILTER(_CustomersWithOrders, [@OrderCount] >= 2))
RETURN
    DIVIDE(_RepeatCustomers, COUNTROWS(_CustomersWithOrders))""")
M("M33 Avg Orders per Customer", F5, "0.00", f"DIVIDE([M10 Total Orders (All Statuses)], {_CUST})")
M("M34 Simple CLV", F5, MONEY, "DIVIDE([M06 Gross Profit], [M30 Active Customers])")
M("M35 Cohort Retention %", F5, "0.0%", f"""
VAR _Active = {_CUST}
VAR _CohortSize = CALCULATE(COUNTROWS('md_customer'), KEEPFILTERS(NOT ISBLANK('md_customer'[customer_cohort_year])))
RETURN
    IF(ISBLANK(_Active), BLANK(), DIVIDE(_Active, _CohortSize))""")
M("M36 Customer Count", F5, INT_, "COUNTROWS('md_customer')")

# --- 06 Reviews
M("M40 Average Rating", F6, "0.00", "AVERAGE('txn_review'[review_rating])")
M("M41 Low Rating Share %", F6, "0.0%", "DIVIDE(CALCULATE(COUNTROWS('txn_review'), 'txn_review'[review_rating] <= 2), COUNTROWS('txn_review'))")
M("M41b Low Rating Share % (>=30 reviews)", F6, "0.0%", "IF([M43 Review Count] >= 30, [M41 Low Rating Share %])")
M("M42 Review Coverage Rate %", F6, "0.0%", "DIVIDE(DISTINCTCOUNT('txn_review'[sales_order_id]), [M10b Eligible Orders])")
M("M43 Review Count", F6, INT_, "COUNTROWS('txn_review')")
M("M43b Review Count (>=30 reviews)", F6, INT_, """
VAR _n = [M43 Review Count]
RETURN
    IF(_n >= 30, _n)""")
M("M40b Average Rating (>=30 reviews)", F6, "0.00", "IF([M43 Review Count] >= 30, [M40 Average Rating])")

# --- 07 Inventory
M("M50 Stockout Rate %", F7, "0.0%",
  "DIVIDE(CALCULATE(COUNTROWS('txn_inventory_snapshot'), 'txn_inventory_snapshot'[inventory_stockout_flag] = TRUE()), COUNTROWS('txn_inventory_snapshot'))")
M("M51 Total Stockout Days", F7, INT_, "SUM('txn_inventory_snapshot'[inventory_stockout_days])")
M("M52 Avg Sell-Through Rate", F7, "0.0%", "AVERAGE('txn_inventory_snapshot'[inventory_sell_through_rate])")
M("M53 Median Cover Days", F7, "#,0", "MEDIAN('txn_inventory_snapshot'[inventory_cover_days])")
M("M54 Avg Fill Rate", F7, "0.0%", "AVERAGE('txn_inventory_snapshot'[inventory_fill_rate])")
M("M55 Ending Stock On Hand", F7, INT_, """
-- Semi-additive: stock of the last snapshot inside the current filter context
VAR _LastSnapshot = CALCULATE(MAX('txn_inventory_snapshot'[snapshot_date]))
RETURN
    CALCULATE(SUM('txn_inventory_snapshot'[inventory_stock_on_hand]), 'dim_date'[date] = _LastSnapshot)""")

# --- 08 Web & Forecast
M("M60 Total Sessions", F8, INT_, "SUM('txn_web_traffic_daily'[web_sessions])")
M("M60b Unique Visitors", F8, INT_, "SUM('txn_web_traffic_daily'[web_unique_visitors])")
M("M60c Page Views", F8, INT_, "SUM('txn_web_traffic_daily'[web_page_views])")
M("M61 Web Conversion Rate %", F8, "0.00%", """
-- Web traffic starts 2013-01-01 (Q20): orders before that date are excluded from the numerator
VAR _Sessions = [M60 Total Sessions]
VAR _Orders = CALCULATE([M10 Total Orders (All Statuses)], KEEPFILTERS('dim_date'[date] >= DATE(2013, 1, 1)))
RETURN
    IF(ISBLANK(_Sessions) || _Sessions = 0, BLANK(), DIVIDE(_Orders, _Sessions))""")
M("M10d Orders (Web Period from 2013)", F8, INT_, """
-- Orders limited to the web-traffic period (2013-01-01 onward, Q20) for Sessions vs Orders charts
CALCULATE([M10 Total Orders (All Statuses)], KEEPFILTERS('dim_date'[date] >= DATE(2013, 1, 1)))""")
M("M62 Orders by Channel", F8, INT_, "[M10 Total Orders (All Statuses)]")
M("M70 Actual vs Forecast Revenue", F8, MONEY, """
-- Actual part from sales.csv (2012-2022). Forecast part PENDING until the 548-day template file is provided (spec C2).
SUM('stg_sales_daily'[Revenue])""")
M("M70b Actual vs Forecast COGS", F8, MONEY, """
-- Actual part from sales.csv (2012-2022). Forecast part PENDING (spec C2).
SUM('stg_sales_daily'[COGS])""")

# --- 09 QA & Governance
M("M80 Eligible Orders Missing Shipment", F9, INT_,
  "CALCULATE(COUNTROWS('txn_sales_order'), 'txn_sales_order'[shipment_missing_flag] = TRUE())")
M("M81 Duplicate Order-SKU Lines", F9, INT_, """
COUNTROWS('txn_sales_order_line')
    - COUNTROWS(SUMMARIZE('txn_sales_order_line', 'txn_sales_order_line'[sales_order_id], 'txn_sales_order_line'[product_id]))""")
M("M82 Days COGS > Revenue", F9, INT_, "COUNTROWS(FILTER('stg_sales_daily', 'stg_sales_daily'[COGS] > 'stg_sales_daily'[Revenue]))")
M("M83 Payments Total", F9, MONEY, "SUM('txn_payment'[payment_value])")
M("M84 sales.csv Revenue", F9, MONEY, "SUM('stg_sales_daily'[Revenue])")
M("M85 sales.csv COGS", F9, MONEY, "SUM('stg_sales_daily'[COGS])")
def _recon_diff(expr, comment=""):
    # Reconciliation follows only the date slicers: sales.csv / payments cannot be split by product, region, channel or status
    return f"""{comment}
VAR _d =
    ROUND(
        CALCULATE(
            {expr},
            REMOVEFILTERS('md_product'), REMOVEFILTERS('md_promotion'), REMOVEFILTERS('md_geography'), REMOVEFILTERS('md_channel'),
            REMOVEFILTERS('md_order_status'), REMOVEFILTERS('md_customer'), REMOVEFILTERS('md_payment_method')
        ),
        2
    )
RETURN
    IF(_d = 0, 0, _d)"""
M("M86 Diff Gross Sales vs sales.csv", F9, MONEY, _recon_diff("[M01 Gross Sales] - [M84 sales.csv Revenue]",
  "-- Reconciliation follows only the date slicers: sales.csv / payments cannot be split by product, region, channel or status"))
M("M87 Diff Net Sales vs Payments", F9, MONEY, _recon_diff("[M03 Net Sales] - [M83 Payments Total]"))
M("M88 Diff COGS vs sales.csv", F9, MONEY, _recon_diff("[M05_All COGS (All Statuses)] - [M85 sales.csv COGS]"))

# --- 10 Helpers & labels (Top/Bottom N without visual-level TopN filters)
M("H01 Top 10 City Net Revenue", F10, MONEY, """
VAR _Rev = [M04 Net Revenue]
VAR _Rank = RANKX(ALLSELECTED('md_geography'[geography_city]), [M04 Net Revenue], , DESC)
RETURN
    IF(NOT ISBLANK(_Rev) && _Rank <= 10, _Rev)""")
M("H02 Promotion Net Sales (excl. no-promo)", F10, MONEY, """
-- Scatter of 50 promotions: hide the blank member (= lines without promotion)
IF(NOT ISBLANK(SELECTEDVALUE('md_promotion'[promotion_id])), [M03 Net Sales])""")
M("H03 Promotion Gross Margin % (excl. no-promo)", F10, "0.0%", """
IF(NOT ISBLANK(SELECTEDVALUE('md_promotion'[promotion_id])), [M07 Gross Margin %])""")
for side, col, lab in (("T10", "product_gp_rank_desc", "Top"), ("B10", "product_gp_rank_asc", "Bottom")):
    for base, fmt in (("M04 Net Revenue", MONEY), ("M06 Gross Profit", MONEY), ("M07 Gross Margin %", "0.0%"), ("M11b Eligible Units Sold", INT_)):
        M(f"{side} SKU {base[4:]}", F10, fmt, f"""
-- {lab} 10 SKU by lifetime gross profit (static rank column in md_product)
VAR _Rank = SELECTEDVALUE('md_product'[{col}])
RETURN
    IF(NOT ISBLANK(_Rank) && _Rank <= 10, [{base}])""")


def label(name, src, pp=False):
    val = 'FORMAT(ABS(_v) * 100, "0.00") & " điểm %"' if pp else 'FORMAT(ABS(_v), "0.0%")'
    M(name, F10, "", f"""
VAR _v = [{src}]
RETURN
    IF(ISBLANK(_v), "YoY: chọn 1 năm (2014–2022)", IF(_v >= 0, "▲ ", "▼ ") & {val} & " so với cùng kỳ")""")


label("L04 Net Revenue YoY Label", "M08 Net Revenue YoY %")
label("L07 Gross Margin YoY Label", "M07b Gross Margin YoY (pp)", pp=True)
label("L10b Eligible Orders YoY Label", "M10c Eligible Orders YoY %")
label("L12 AOV YoY Label", "M12c AOV YoY %")
MEASURE_NAMES = {m[0] for m in MEASURES}


def measures_tmdl():
    out = []
    for name, folder, fmt, dax in MEASURES:
        out.append(f"\tmeasure {q(name)} =")
        out.append(indent(dax, 3))
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out.append(f"\t\tdisplayFolder: {folder}")
        out.append(f"\t\tlineageTag: {tag()}")
        out.append("")
    return "\n".join(out)


TABLES["_measures"] = table_tmdl("_measures", [Col("_placeholder", "int64", kind="ct", hidden=True)], "calculated",
                                 'ROW("_placeholder", 0)', measures=measures_tmdl())

# ---------- QA tables (Page 8) ----------
_checks = [
    (1, "M01 Gross Sales  vs  Σ sales.csv[Revenue]", "[M01 Gross Sales]", "[M84 sales.csv Revenue]"),
    (2, "M03 Net Sales  vs  Σ payments.csv[payment_value]", "[M03 Net Sales]", "[M83 Payments Total]"),
    (3, "M05_All COGS (làm tròn theo ngày)  vs  Σ sales.csv[COGS]", "[M05_All COGS (All Statuses)]", "[M85 sales.csv COGS]"),
    (4, "M03b Eligible Net Sales  vs  Benchmark QA", "[M03b Eligible Net Sales]", "13721393512.99"),
    (5, "M24 Refund Amount  vs  Benchmark QA", "[M24 Refund Amount]", "510598506.55"),
    (6, "M04 Net Revenue  vs  Benchmark QA", "[M04 Net Revenue]", "13210795006.44"),
    (7, "M05 COGS (Eligible)  vs  Benchmark QA", "[M05 COGS]", "12392176655.41"),
    (8, "M06 Gross Profit  vs  Benchmark QA", "[M06 Gross Profit]", "818618351.03"),
    (9, "Số đơn txn_sales_order  vs  orders.csv (646,945)", "COUNTROWS('txn_sales_order')", "646945"),
    (10, "Số dòng txn_sales_order_line  vs  order_items.csv (714,669)", "COUNTROWS('txn_sales_order_line')", "714669"),
]
_rows = ",\n    ".join(
    f'ROW("check_order", {i}, "check_name", "{n}", "model_value", ROUND({mv}, 2) * 1.0, "source_value", ROUND({sv}, 2) * 1.0)'
    for i, n, mv, sv in _checks)
TABLES["qa_reconciliation"] = table_tmdl("qa_reconciliation", [
    Col("check_order", "int64", kind="ct", fmt="0"),
    Col("check_name", "string", kind="ct"),
    Col("model_value", "double", kind="ct", fmt="#,0.00"),
    Col("source_value", "double", kind="ct", fmt="#,0.00"),
    Col("difference", "double", kind="ct", fmt="#,0.00"),
], "calculated", f"""
VAR _Checks =
    UNION(
    {_rows}
    )
RETURN
    ADDCOLUMNS(_Checks, "difference", ROUND([model_value] - [source_value], 2))""")

_dict = [
    ("M01", "Gross Sales", "Σ quantity × unit_price (mọi trạng thái)", "16,430,476,585.53"),
    ("M02", "Discount Amount", "Σ discount_amount", "749,607,320.10"),
    ("M03", "Net Sales", "M01 − M02 = Σ payments", "15,680,869,265.43"),
    ("M04", "Net Revenue (CHUẨN)", "Net Sales đơn hợp lệ (delivered/shipped/returned) − Refund", "13,210,795,006.44"),
    ("M05", "COGS (CHUẨN)", "Σ quantity × product cost, đơn hợp lệ", "12,392,176,655.41"),
    ("M06", "Gross Profit", "M04 − M05", "818,618,351.03"),
    ("M07", "Gross Margin %", "M06 / M04", "6.20%"),
    ("M10", "Total Orders", "Distinct order_id trên bảng line (mọi trạng thái)", "646,945"),
    ("M12", "AOV", "M04 / Eligible Orders", ""),
    ("M14", "Cancellation Rate %", "Đơn cancelled / tổng đơn", "9.19%"),
    ("M15", "Order Return Rate %", "Đơn returned / (delivered + returned)", "6.54%"),
    ("M15b", "Returned Order Share %", "Đơn returned / tổng đơn", "5.59%"),
    ("M20", "Discount Rate %", "M02 / M01", "4.56%"),
    ("M21", "Promo Line Share %", "Dòng có promo_id / tổng dòng", "38.66%"),
    ("M22", "Price Realization %", "M01 / Σ quantity × giá niêm yết", "92.86%"),
    ("M24", "Refund Amount", "Σ refund_amount", "510,598,506.55"),
    ("M26", "Avg Preparation Time", "ship_date − order_date (ngày)", "1.50"),
    ("M27", "Avg Transit Time", "delivery_date − ship_date (ngày)", "4.50"),
    ("M28", "On-Time SLA %", "Prep + Transit <= 5 ngày", "41.72%"),
    ("M32", "Repeat Purchase Rate %", "Khách >= 2 đơn / khách có đơn", "75.23%"),
    ("M33", "Avg Orders per Customer", "Tổng đơn / khách có đơn", "7.17"),
    ("M40", "Average Rating", "AVERAGE(rating)", "3.94"),
    ("M41", "Low Rating Share %", "Rating <= 2 / tổng review", "13.1%"),
    ("M53", "Median Cover Days", "MEDIAN(days_of_supply), không lọc", "240"),
    ("M61", "Web Conversion Rate %", "Đơn / Sessions (từ 2013)", "1.13% → 0.33%"),
    ("M70", "Actual vs Forecast", "sales.csv + file dự báo 548 ngày (đang chờ)", "PENDING"),
]
_drows = ",\n        ".join('{"%s", "%s", "%s", "%s"}' % r for r in _dict)
TABLES["qa_metric_dictionary"] = table_tmdl("qa_metric_dictionary", [
    Col("metric_code", "string", kind="ct"), Col("metric_name", "string", kind="ct"),
    Col("metric_definition", "string", kind="ct"), Col("metric_benchmark", "string", kind="ct"),
], "calculated", f"""
DATATABLE(
    "metric_code", STRING, "metric_name", STRING, "metric_definition", STRING, "metric_benchmark", STRING,
    {{
        {_drows}
    }}
)""")

# ---------- expressions / relationships / model ----------
EXPRESSIONS = f'''expression prm_data_directory = "{DATA_DIR}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]
	lineageTag: {tag()}

	annotation PBI_ResultType = Text

expression qry_customer_order_stats =
		let
		    Source = Csv.Document(File.Contents(prm_data_directory & "orders.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
		    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
		    Selected = Table.SelectColumns(Promoted, {{"order_date", "customer_id"}}),
		    Typed = Table.TransformColumnTypes(Selected, {{{{"order_date", type date}}, {{"customer_id", Int64.Type}}}}, "en-US"),
		    Grouped = Table.Group(Typed, {{"customer_id"}}, {{{{"customer_first_order_date", each List.Min([order_date]), type date}}, {{"customer_order_count", each Table.RowCount(_), Int64.Type}}}})
		in
		    Grouped
	lineageTag: {tag()}

	annotation PBI_ResultType = Table
'''

RELS = [  # from_table.col -> to_table.col, active
    ("txn_sales_order.sales_order_date", "dim_date.date", True),
    ("txn_sales_order.customer_id", "md_customer.customer_id", True),
    ("txn_sales_order.geography_zip_id", "md_geography.geography_zip_id", True),
    ("txn_sales_order.order_status", "md_order_status.order_status", True),
    ("txn_sales_order.sales_order_source_id", "md_channel.channel_id", True),
    ("txn_sales_order.payment_method_id", "md_payment_method.payment_method_id", True),
    ("txn_sales_order_line.sales_order_id", "txn_sales_order.sales_order_id", True),
    ("txn_sales_order_line.product_id", "md_product.product_id", True),
    ("txn_sales_order_line.promotion_id", "md_promotion.promotion_id", True),
    ("txn_sales_order_line.secondary_promotion_id", "md_promotion.promotion_id", False),
    ("txn_payment.sales_order_id", "txn_sales_order.sales_order_id", True),
    ("txn_shipment.sales_order_id", "txn_sales_order.sales_order_id", True),
    ("txn_shipment.ship_date", "dim_date.date", False),
    ("txn_shipment.delivery_date", "dim_date.date", False),
    ("txn_return.sales_order_id", "txn_sales_order.sales_order_id", True),
    ("txn_return.product_id", "md_product.product_id", True),
    ("txn_return.return_reason_id", "md_return_reason.return_reason_id", True),
    ("txn_return.return_date", "dim_date.date", False),
    ("txn_review.sales_order_id", "txn_sales_order.sales_order_id", True),
    ("txn_review.product_id", "md_product.product_id", True),
    ("txn_review.review_date", "dim_date.date", False),
    ("txn_inventory_snapshot.product_id", "md_product.product_id", True),
    ("txn_inventory_snapshot.snapshot_date", "dim_date.date", True),
    ("txn_web_traffic_daily.web_traffic_date", "dim_date.date", True),
    ("stg_sales_daily.sales_date", "dim_date.date", True),
]


def relationships_tmdl():
    out = []
    for f, t, active in RELS:
        out.append(f"relationship {tag()}")
        if not active:
            out.append("\tisActive: false")
        out.append(f"\tfromColumn: {f}")
        out.append(f"\ttoColumn: {t}")
        out.append("")
    return "\n".join(out)


TABLE_ORDER = ["_measures", "dim_date", "md_customer", "md_geography", "md_product", "md_promotion", "md_order_status",
               "md_channel", "md_payment_method", "md_return_reason", "txn_sales_order", "txn_sales_order_line",
               "txn_payment", "txn_shipment", "txn_return", "txn_review", "txn_inventory_snapshot",
               "txn_web_traffic_daily", "stg_sales_daily", "qa_reconciliation", "qa_metric_dictionary"]
assert set(TABLE_ORDER) == set(TABLES), set(TABLES) ^ set(TABLE_ORDER)

MODEL = """model Model
	culture: en-US
	defaultPowerBIDataSourceVersion: powerBI_V3
	discourageImplicitMeasures
	sourceQueryCulture: en-US
	dataAccessOptions
		legacyRedirects
		returnErrorValuesAsNull

annotation __PBI_TimeIntelligenceEnabled = 0

annotation PBI_ProTooling = ["DevMode"]

annotation PBI_QueryOrder = %s

%s

ref cultureInfo en-US
""" % (json.dumps(["prm_data_directory", "qry_customer_order_stats"] + [t for t in TABLE_ORDER if t in (
    "md_customer", "md_geography", "md_product", "md_promotion", "txn_sales_order", "txn_sales_order_line", "txn_payment",
    "txn_shipment", "txn_return", "txn_review", "txn_inventory_snapshot", "txn_web_traffic_daily", "stg_sales_daily")]),
       "\n".join(f"ref table {q(t)}" for t in TABLE_ORDER))


def build_model():
    tdir = os.path.join(SM, "tables")
    if os.path.isdir(tdir):
        shutil.rmtree(tdir)
    for name, text in TABLES.items():
        write(os.path.join(tdir, f"{name}.tmdl"), text)
    write(os.path.join(SM, "expressions.tmdl"), EXPRESSIONS)
    write(os.path.join(SM, "relationships.tmdl"), relationships_tmdl())
    write(os.path.join(SM, "model.tmdl"), MODEL)


# =====================================================================================
#  REPORT (PBIR)
# =====================================================================================
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
W, H, X0, CW, GAP = 1920, 1080, 216, 1688, 16


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def num(v):
    return {"expr": {"Literal": {"Value": f"{v}D"}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def fcol(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def fmeas(prop):
    assert prop in MEASURE_NAMES, f"unknown measure {prop}"
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_measures"}}, "Property": prop}}


def C(entity, prop, display=None):
    return ("col", entity, prop, display)


def Mx(prop, display=None):
    return ("meas", "_measures", prop, display)


def proj(item):
    kind, entity, prop, display = item
    p = {"field": fcol(entity, prop) if kind == "col" else fmeas(prop),
         "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}
    if display:
        p["displayName"] = display
    return p


def qref(item):
    return f"{item[1]}.{item[2]}"


def field(item):
    return fcol(item[1], item[2]) if item[0] == "col" else fmeas(item[2])


class Page:
    def __init__(self, pid, display, title, question):
        self.pid, self.display, self.title, self.question = pid, display, title, question
        self.visuals = []
        self.z = 1000

    def add(self, name, x, y, w, h, visual, vco=None, hidden=False):
        self.z += 10
        visual = dict(visual)
        if vco:
            visual["visualContainerObjects"] = vco
        v = {"$schema": VC_SCHEMA, "name": f"{self.pid}_{name}"[:50],
             "position": {"x": round(x, 2), "y": round(y, 2), "z": self.z, "height": round(h, 2), "width": round(w, 2),
                          "tabOrder": self.z},
             "visual": visual}
        if hidden:
            v["isHidden"] = True
        self.visuals.append(v)
        return v


def title_vco(text, subtitle_measure=None, size=12):
    vco = {"title": [{"properties": {"show": lit(True), "text": lit(text), "fontSize": num(size),
                                     "fontColor": color(TEXT), "bold": lit(True)}}]}
    if subtitle_measure:
        vco["subTitle"] = [{"properties": {"show": lit(True), "text": {"expr": fmeas(subtitle_measure)},
                                           "fontColor": color(GREY), "fontSize": num(9)}}]
    return vco


PLAIN_VCO = {
    "background": [{"properties": {"show": lit(False)}}],
    "border": [{"properties": {"show": lit(False)}}],
    "dropShadow": [{"properties": {"show": lit(False)}}],
    "title": [{"properties": {"show": lit(False)}}],
    "visualHeader": [{"properties": {"show": lit(False)}}],
}


def query(roles, sort=None):
    qs = {role: {"projections": [proj(i) for i in items]} for role, items in roles.items() if items}
    out = {"queryState": qs}
    if sort:
        out["sortDefinition"] = {"sort": [{"field": field(i), "direction": d} for i, d in sort], "isDefaultSort": False}
    return out


def series_colors(items_colors):
    return [{"properties": {"fill": color(c)}, "selector": {"metadata": qref(i)}} for i, c in items_colors]


# ---------- visual builders ----------
def card(page, name, x, y, w, h, measure, title, subtitle=None, value_color=NAVY):
    page.add(name, x, y, w, h, {
        "visualType": "card",
        "query": query({"Values": [Mx(measure)]}),
        "objects": {
            "labels": [{"properties": {"color": color(value_color), "fontSize": num(26), "labelDisplayUnits": num(0)}}],
            "categoryLabels": [{"properties": {"show": lit(False)}}],
        },
        "drillFilterOtherVisuals": True,
    }, title_vco(title, subtitle, size=11))


def kpi_row(page, items, y=96, h=112):
    n = len(items)
    w = (CW - (n - 1) * GAP) / n
    for i, it in enumerate(items):
        measure, title = it[0], it[1]
        sub = it[2] if len(it) > 2 else None
        colr = it[3] if len(it) > 3 else NAVY
        card(page, f"kpi{i + 1}", X0 + i * (w + GAP), y, w, h, measure, title, sub, colr)


def chart(page, name, x, y, w, h, vtype, roles, title, sort=None, colors=None, labels=False, extra_objects=None):
    objects = {}
    if colors:
        objects["dataPoint"] = series_colors(colors)
    if labels:
        objects["labels"] = [{"properties": {"show": lit(True), "fontSize": num(9)}}]
    if extra_objects:
        objects.update(extra_objects)
    vis = {"visualType": vtype, "query": query(roles, sort), "drillFilterOtherVisuals": True}
    if objects:
        vis["objects"] = objects
    page.add(name, x, y, w, h, vis, title_vco(title))


def gradient_rule(item, lo="#FFFFFF", hi=CYAN):
    return {"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
        "Input": field(item),
        "FillRule": {"linearGradient2": {
            "min": {"color": {"Literal": {"Value": f"'{lo}'"}}},
            "max": {"color": {"Literal": {"Value": f"'{hi}'"}}},
            "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
        "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": qref(item)}}


def matrix(page, name, x, y, w, h, rows, cols, values, title, gradients=None):
    objects = {"values": [gradient_rule(i, *g) for i, g in (gradients or [])]} if gradients else {}
    vis = {"visualType": "pivotTable", "query": query({"Rows": rows, "Columns": cols, "Values": values}),
           "drillFilterOtherVisuals": True}
    if objects:
        vis["objects"] = objects
    page.add(name, x, y, w, h, vis, title_vco(title))


def table(page, name, x, y, w, h, values, title, sort=None):
    page.add(name, x, y, w, h, {"visualType": "tableEx", "query": query({"Values": values}, sort),
                                "drillFilterOtherVisuals": True}, title_vco(title))


def textbox(page, name, x, y, w, h, paragraphs, bg=None, z_bottom=False):
    vco = json.loads(json.dumps(PLAIN_VCO))
    if bg:
        vco["background"] = [{"properties": {"show": lit(True), "color": color(bg), "transparency": num(0)}}]
    v = page.add(name, x, y, w, h, {"visualType": "textbox",
                                    "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]}}, vco)
    if z_bottom:
        v["position"]["z"] = 0
        v["position"]["tabOrder"] = 0


def para(text, size=10, bold=False, col=TEXT, align="left"):
    style = {"fontSize": f"{size}pt", "color": col, "fontFamily": "Segoe UI"}
    if bold:
        style["fontWeight"] = "bold"
    return {"textRuns": [{"value": text, "textStyle": style}], "horizontalTextAlignment": align}


SLICERS = [  # (entity, column, label, sync group)
    ("dim_date", "Year", "Năm", "sync_year"),
    ("dim_date", "Quarter", "Quý", "sync_quarter"),
    ("md_product", "product_category", "Danh mục", "sync_category"),
    ("md_geography", "geography_region", "Vùng", "sync_region"),
    ("md_channel", "channel_name", "Kênh", "sync_channel"),
    ("md_order_status", "revenue_eligible_flag", "Đơn hợp lệ (M04)", "sync_status"),
]


def header(page, pages):
    # left navigation panel
    textbox(page, "nav_bg", 0, 0, 200, H, [para(" ", 8)], bg=NAVY, z_bottom=True)
    textbox(page, "nav_logo", 12, 16, 176, 80, [para("FASHION", 18, True, "#FFFFFF"),
                                                 para("ANALYTICS · 2012–2022", 9, False, "#C9D6E8")])
    for i, p in enumerate(pages):
        active = p.pid == page.pid
        page.add(f"nav{i + 1}", 8, 120 + i * 60, 184, 50, {
            "visualType": "actionButton",
            "objects": {
                "icon": [{"properties": {"show": lit(False)}}],
                "outline": [{"properties": {"show": lit(False)}}],
                "text": [{"properties": {"show": lit(True)}},
                         {"properties": {"text": lit(p.display), "fontColor": color("#FFFFFF"), "fontSize": num(11),
                                         "horizontalAlignment": lit("left"), "bold": lit(active)},
                          "selector": {"id": "default"}}],
                "fill": [{"properties": {"show": lit(True)}},
                         {"properties": {"fillColor": color(CYAN if active else NAVY), "transparency": num(0 if active else 0)},
                          "selector": {"id": "default"}}],
            },
        }, {
            "background": [{"properties": {"show": lit(False)}}],
            "border": [{"properties": {"show": lit(False)}}],
            "dropShadow": [{"properties": {"show": lit(False)}}],
            "visualHeader": [{"properties": {"show": lit(False)}}],
            "visualLink": [{"properties": {"show": lit(True), "type": lit("PageNavigation"),
                                           "navigationSection": lit(p.pid)}}],
        })
    textbox(page, "nav_foot", 12, 1000, 176, 64, [para("Nguồn: 13 CSV trong Data/", 8, False, "#C9D6E8"),
                                                  para("Spec v1.1 · TMDL/PBIR", 8, False, "#C9D6E8")])
    # page title + business question
    textbox(page, "title", X0, 6, 560, 76, [para(page.title, 18, True, NAVY), para(page.question, 10, False, GREY)])
    # global slicers (synced across all pages)
    sx, sw = 792, (W - 16 - 792 - 5 * 12) / 6
    for i, (ent, colname, lab, grp) in enumerate(SLICERS):
        page.add(f"slicer{i + 1}", sx + i * (sw + 12), 10, sw, 68, {
            "visualType": "slicer",
            "query": query({"Values": [C(ent, colname, lab)]}),
            "objects": {
                "data": [{"properties": {"mode": lit("Dropdown")}}],
                "header": [{"properties": {"show": lit(True), "fontColor": color(GREY), "textSize": num(9)}}],
                "items": [{"properties": {"textSize": num(10)}}],
            },
            "syncGroup": {"groupName": grp, "fieldChanges": True, "filterChanges": True},
            "drillFilterOtherVisuals": True,
        }, {"title": [{"properties": {"show": lit(False)}}]})


# ---------- page definitions ----------
P = [Page("p1_executive", "1 · Tổng quan", "Tổng quan điều hành",
          "Kinh doanh đang đi thế nào và điểm gãy 2019 tác động ra sao?"),
     Page("p2_sales", "2 · Bán hàng & SP", "Bán hàng & Sản phẩm",
          "Sản phẩm/phân khúc nào bán tốt hoặc đang kéo tụt doanh số?"),
     Page("p3_promotions", "3 · Khuyến mãi", "Khuyến mãi & Giá",
          "Khuyến mãi (38.7% dòng đơn) có thực sự mang lại hiệu quả biên lợi nhuận?"),
     Page("p4_customers", "4 · Khách hàng", "Phân tích Khách hàng",
          "Ai đang mua hàng và khách hàng có quay lại sau năm 2019 không?"),
     Page("p5_operations", "5 · Vận hành & CX", "Vận hành, Trả hàng & Đánh giá",
          "Đơn hàng đi đâu và vì sao bị trả hàng / đánh giá thấp?"),
     Page("p6_marketing", "6 · Marketing & Web", "Marketing & Web Funnel",
          "Vì sao truy cập tăng gấp đôi nhưng đơn hàng giảm một nửa từ 2019?"),
     Page("p7_inventory", "7 · Tồn kho", "Chỉ báo Sức khỏe Tồn kho",
          "Cung ứng, ngày hết hàng và tốc độ bán hết biến động thế nào?"),
     Page("p8_forecast_qa", "8 · Dự báo & QA", "Dự báo & Chất lượng Dữ liệu",
          "Số liệu có khớp 100% với nguồn đối soát không?")]
p1, p2, p3, p4, p5, p6, p7, p8 = P
YM = C("dim_date", "Year Month", "Tháng")
YR = C("dim_date", "Year", "Năm")
ASC, DESC = "Ascending", "Descending"
R1, RH = 222, 413          # chart row 1 y, row height
R2 = R1 + RH + GAP          # chart row 2 y

# ---- Page 1
kpi_row(p1, [("M04 Net Revenue", "Net Revenue (M04)", "L04 Net Revenue YoY Label"),
             ("M07 Gross Margin %", "Gross Margin % (M07)", "L07 Gross Margin YoY Label"),
             ("M10b Eligible Orders", "Đơn hợp lệ (M10b)", "L10b Eligible Orders YoY Label"),
             ("M12 AOV", "AOV (M12)", "L12 AOV YoY Label"),
             ("M14 Cancellation Rate %", "Tỷ lệ hủy (M14)", None, RED),
             ("M15 Order Return Rate %", "Tỷ lệ trả (M15)", None, RED),
             ("M40 Average Rating", "Rating TB (M40)", None, GREEN)])
chart(p1, "v1_rev_trend", X0, R1, 1000, RH, "lineClusteredColumnComboChart",
      {"Category": [YM], "Y": [Mx("M04 Net Revenue", "Net Revenue")], "Y2": [Mx("M08 Net Revenue YoY %", "YoY %")]},
      "Net Revenue (cột) & YoY % (đường) theo tháng", sort=[(YM, ASC)],
      colors=[(Mx("M04 Net Revenue"), NAVY), (Mx("M08 Net Revenue YoY %"), AMBER)])
chart(p1, "v2_category", X0 + 1016, R1, 672, RH, "lineClusteredColumnComboChart",
      {"Category": [C("md_product", "product_category", "Danh mục")], "Y": [Mx("M04 Net Revenue", "Net Revenue")],
       "Y2": [Mx("M07 Gross Margin %", "Gross Margin %")]},
      "Net Revenue & Gross Margin % theo danh mục", sort=[(Mx("M04 Net Revenue"), DESC)], labels=True,
      colors=[(Mx("M04 Net Revenue"), NAVY), (Mx("M07 Gross Margin %"), GREEN)])
chart(p1, "v3_orders_aov", X0, R2, 1000, RH, "lineClusteredColumnComboChart",
      {"Category": [YR], "Y": [Mx("M10 Total Orders (All Statuses)", "Số đơn (mọi trạng thái)")], "Y2": [Mx("M12 AOV", "AOV")]},
      "Phân kỳ: Số đơn giảm 58% (2015→2021) vs AOV theo năm", sort=[(YR, ASC)], labels=True,
      colors=[(Mx("M10 Total Orders (All Statuses)"), NAVY), (Mx("M12 AOV"), CYAN)])
chart(p1, "v4a_region", X0 + 1016, R2, 300, RH, "clusteredBarChart",
      {"Category": [C("md_geography", "geography_region", "Vùng")], "Y": [Mx("M04 Net Revenue", "Net Revenue")]},
      "Net Revenue theo vùng", sort=[(Mx("M04 Net Revenue"), DESC)], labels=True, colors=[(Mx("M04 Net Revenue"), NAVY)])
chart(p1, "v4b_city", X0 + 1332, R2, 356, RH, "clusteredBarChart",
      {"Category": [C("md_geography", "geography_city", "Thành phố")], "Y": [Mx("H01 Top 10 City Net Revenue", "Net Revenue")]},
      "Top 10 thành phố theo Net Revenue", sort=[(Mx("H01 Top 10 City Net Revenue"), DESC)],
      colors=[(Mx("H01 Top 10 City Net Revenue"), CYAN)])

# ---- Page 2
kpi_row(p2, [("M04 Net Revenue", "Net Revenue (M04)"), ("M11b Eligible Units Sold", "Sản lượng hợp lệ (M11b)"),
             ("M13 UPT", "Sản phẩm / đơn (M13)"), ("M22 Price Realization %", "Thực thu giá (M22)"),
             ("M07 Gross Margin %", "Gross Margin % (M07)", None, GREEN)])
chart(p2, "v1_treemap", X0, R1, 560, RH, "treemap",
      {"Group": [C("md_product", "product_category", "Danh mục")], "Details": [C("md_product", "product_segment", "Segment")],
       "Values": [Mx("M04 Net Revenue", "Net Revenue")]}, "Net Revenue: Danh mục × Segment")
chart(p2, "v2_pareto", X0 + 576, R1, 1112, RH, "lineClusteredColumnComboChart",
      {"Category": [C("md_product", "product_pareto_bucket", "Nhóm SKU (top % theo doanh thu)")],
       "Y": [Mx("M04 Net Revenue", "Net Revenue")], "Y2": [Mx("M09 Pareto Cumulative Revenue %", "% doanh thu cộng dồn")]},
      "Pareto 80/20: doanh thu theo nhóm 5% SKU & % cộng dồn", sort=[(C("md_product", "product_pareto_bucket"), ASC)],
      colors=[(Mx("M04 Net Revenue"), NAVY), (Mx("M09 Pareto Cumulative Revenue %"), RED)])
matrix(p2, "v3_heatmap", X0, R2, 640, RH, [C("md_product", "product_color", "Màu")], [C("md_product", "product_size", "Size")],
       [Mx("M11 Total Units Sold", "Units"), Mx("M07 Gross Margin %", "GM %")], "Heatmap Size × Màu: Units Sold & Gross Margin %",
       gradients=[(Mx("M11 Total Units Sold"), ("#FFFFFF", CYAN)), (Mx("M07 Gross Margin %"), ("#FDECEC", GREEN))])
chart(p2, "v4_price_real", X0 + 656, R2, 400, RH, "clusteredBarChart",
      {"Category": [C("md_product", "product_category", "Danh mục"), C("md_product", "product_segment", "Segment")],
       "Y": [Mx("M22 Price Realization %", "Price Realization %")]},
      "Thực thu giá (M22) theo Danh mục → Segment", sort=[(Mx("M22 Price Realization %"), DESC)], labels=True,
      colors=[(Mx("M22 Price Realization %"), CYAN)])
_tw = CW - 1072
table(p2, "v5_top10", X0 + 1072, R2, _tw, (RH - GAP) / 2,
      [C("md_product", "product_sku_label", "SKU"), C("md_product", "product_category", "Danh mục"),
       Mx("T10 SKU Net Revenue", "Net Revenue"), Mx("T10 SKU Gross Profit", "Gross Profit"), Mx("T10 SKU Gross Margin %", "GM %")],
      "Top 10 SKU theo lợi nhuận gộp (xếp hạng toàn kỳ)", sort=[(Mx("T10 SKU Gross Profit"), DESC)])
table(p2, "v6_bottom10", X0 + 1072, R2 + (RH + GAP) / 2, _tw, (RH - GAP) / 2,
      [C("md_product", "product_sku_label", "SKU"), C("md_product", "product_category", "Danh mục"),
       Mx("B10 SKU Net Revenue", "Net Revenue"), Mx("B10 SKU Gross Profit", "Gross Profit"), Mx("B10 SKU Gross Margin %", "GM %")],
      "Bottom 10 SKU theo lợi nhuận gộp (xếp hạng toàn kỳ)", sort=[(Mx("B10 SKU Gross Profit"), ASC)])

# ---- Page 3
kpi_row(p3, [("M20 Discount Rate %", "Tỷ lệ chiết khấu (M20)"), ("M21 Promo Line Share %", "Tỷ lệ dòng có KM (M21)"),
             ("M22 Price Realization %", "Thực thu giá (M22)"), ("M23 Promo Net Sales", "Net Sales có KM (M23)"),
             ("M23b Non-Promo Net Sales", "Net Sales không KM (M23b)")])
chart(p3, "v2_scatter", X0, R1, 900, RH, "scatterChart",
      {"Category": [C("md_promotion", "promotion_name", "Chương trình KM")],
       "X": [Mx("H02 Promotion Net Sales (excl. no-promo)", "Net Sales")],
       "Y": [Mx("H03 Promotion Gross Margin % (excl. no-promo)", "Gross Margin %")]},
      "Hiệu quả 50 chương trình KM: Net Sales (X) vs Gross Margin % (Y)")
chart(p3, "v3_trend", X0 + 916, R1, 772, RH, "lineChart",
      # NOTE: in the PBIR file M20 sits on the secondary axis (Y2) with axis titles hidden and markers on (edited 2026-11-09)
      {"Category": [YM], "Y": [Mx("M21 Promo Line Share %", "Promo Line Share % (trục trái)")], "Y2": [Mx("M20 Discount Rate %", "Discount Rate % (trục phải)")]},
      "Xu hướng tỷ lệ chiết khấu & tỷ lệ dòng KM theo tháng", sort=[(YM, ASC)],
      colors=[(Mx("M20 Discount Rate %"), RED), (Mx("M21 Promo Line Share %"), NAVY)])
chart(p3, "v4_stack", X0, R2, 700, RH, "lineClusteredColumnComboChart",
      {"Category": [C("txn_sales_order_line", "promo_stack_type", "Loại KM")], "Y": [Mx("M03 Net Sales", "Net Sales")],
       "Y2": [Mx("M07 Gross Margin %", "Gross Margin %")]},
      "Không KM vs 1 KM vs Xếp chồng 2 KM", sort=[(C("txn_sales_order_line", "promo_stack_type"), ASC)], labels=True,
      colors=[(Mx("M03 Net Sales"), NAVY), (Mx("M07 Gross Margin %"), GREEN)])
matrix(p3, "v5_type_channel", X0 + 716, R2, CW - 716, RH,
       [C("md_promotion", "promotion_type", "Loại KM"), C("md_promotion", "promotion_channel", "Kênh KM")], [],
       [Mx("M03 Net Sales", "Net Sales"), Mx("M02 Discount Amount", "Chiết khấu"), Mx("M20 Discount Rate %", "Discount %"),
        Mx("M10 Total Orders (All Statuses)", "Số đơn"), Mx("M07 Gross Margin %", "GM %")],
       "Hiệu suất theo loại KM (percentage / fixed) và kênh KM")

# ---- Page 4
kpi_row(p4, [("M30 Active Customers", "Khách hoạt động (M30)"), ("M31 New Customers", "Khách mới (M31)"),
             ("M32 Repeat Purchase Rate %", "Tỷ lệ mua lại (M32)", None, GREEN),
             ("M33 Avg Orders per Customer", "Đơn / khách (M33)"), ("M34 Simple CLV", "CLV đơn giản (M34)")])
chart(p4, "v2_new_ret", X0, R1, 560, RH, "columnChart",
      {"Category": [YR], "Y": [Mx("M31 New Customers", "Khách mới"), Mx("M31b Returning Customers", "Khách quay lại")]},
      "Khách mới vs quay lại theo năm (theo ngày mua đầu tiên)", sort=[(YR, ASC)],
      colors=[(Mx("M31 New Customers"), CYAN), (Mx("M31b Returning Customers"), NAVY)])
chart(p4, "v3_age_gender", X0 + 576, R1, 540, RH, "clusteredBarChart",
      {"Category": [C("md_customer", "customer_age_group", "Nhóm tuổi")], "Series": [C("md_customer", "customer_gender", "Giới tính")],
       "Y": [Mx("M30 Active Customers", "Khách hoạt động")]},
      "Khách hoạt động theo nhóm tuổi × giới tính", sort=[(C("md_customer", "customer_age_group"), ASC)])
chart(p4, "v4_acq", X0 + 1132, R1, CW - 1132, RH, "lineClusteredColumnComboChart",
      {"Category": [C("md_customer", "acquisition_channel_id", "Kênh thu hút")], "Y": [Mx("M30 Active Customers", "Khách hoạt động")],
       "Y2": [Mx("M34 Simple CLV", "CLV")]},
      "Kênh thu hút ban đầu: số khách & CLV", sort=[(Mx("M30 Active Customers"), DESC)],
      colors=[(Mx("M30 Active Customers"), NAVY), (Mx("M34 Simple CLV"), GREEN)])
matrix(p4, "v5_cohort", X0, R2, 1000, RH, [C("md_customer", "customer_cohort_year", "Năm mua đầu tiên")], [YR],
       [Mx("M35 Cohort Retention %", "Retention %")], "Cohort Retention: % khách của cohort còn mua theo năm",
       gradients=[(Mx("M35 Cohort Retention %"), ("#FFFFFF", "#6FA8DC"))])
chart(p4, "v6_hist", X0 + 1016, R2, CW - 1016, RH, "clusteredColumnChart",
      {"Category": [C("md_customer", "customer_order_bucket", "Số đơn / khách")], "Y": [Mx("M36 Customer Count", "Số khách")]},
      "Phân bố số đơn mỗi khách (toàn kỳ)", sort=[(C("md_customer", "customer_order_bucket"), ASC)], labels=True,
      colors=[(Mx("M36 Customer Count"), CYAN)])

# ---- Page 5
kpi_row(p5, [("M26 Avg Preparation Time (Days)", "Chuẩn bị TB (ngày)"), ("M27 Avg Transit Time (Days)", "Vận chuyển TB (ngày)"),
             ("M28 On-Time SLA %", "On-Time SLA <=5 ngày", None, RED), ("M24 Refund Amount", "Hoàn tiền (M24)", None, RED),
             ("M15 Order Return Rate %", "Tỷ lệ trả (M15)", None, RED), ("M41 Low Rating Share %", "Rating <=2 sao (M41)", None, RED)])
chart(p5, "v2_status", X0, R1, 520, RH, "clusteredBarChart",
      {"Category": [C("md_order_status", "order_status", "Trạng thái")], "Y": [Mx("M16 Order Status Share %", "% tổng đơn")]},
      "Phân bổ trạng thái đơn hàng (% tổng đơn)", sort=[(Mx("M16 Order Status Share %"), DESC)], labels=True,
      colors=[(Mx("M16 Order Status Share %"), NAVY)])
chart(p5, "v3_reasons", X0 + 536, R1, 640, RH, "lineClusteredColumnComboChart",
      {"Category": [C("md_return_reason", "return_reason_name", "Lý do trả")], "Y": [Mx("M24 Refund Amount", "Tiền hoàn")],
       "Y2": [Mx("M24b Return Count", "Số lượt trả")]},
      "5 lý do trả hàng: tiền hoàn (cột) & số lượt (đường)", sort=[(Mx("M24 Refund Amount"), DESC)],
      colors=[(Mx("M24 Refund Amount"), RED), (Mx("M24b Return Count"), NAVY)])
matrix(p5, "v4_ret_matrix", X0 + 1192, R1, CW - 1192, RH, [C("md_product", "product_category", "Danh mục")],
       [C("md_product", "product_size", "Size")], [Mx("M25b Unit Return Rate %", "% SL trả")],
       "Tỷ lệ trả hàng (số lượng SP trả / SP đã giao): Danh mục × Size", gradients=[(Mx("M25b Unit Return Rate %"), ("#FFFFFF", RED))])
chart(p5, "v5_rating_cat", X0, R2, 560, RH, "clusteredBarChart",
      {"Category": [C("md_product", "product_category", "Danh mục")], "Y": [Mx("M40 Average Rating", "Rating TB")]},
      "Rating trung bình theo danh mục", sort=[(Mx("M40 Average Rating"), DESC)], labels=True,
      colors=[(Mx("M40 Average Rating"), GREEN)])
table(p5, "v6_low_rating", X0 + 576, R2, CW - 576, RH,
      [C("md_product", "product_sku_label", "SKU"), C("md_product", "product_category", "Danh mục"),
       Mx("M43b Review Count (>=30 reviews)", "Số review"), Mx("M40b Average Rating (>=30 reviews)", "Rating TB"),
       Mx("M41b Low Rating Share % (>=30 reviews)", "% rating <=2")],
      "SKU có tỷ lệ đánh giá thấp cao nhất (chỉ SKU >= 30 review)", sort=[(Mx("M41b Low Rating Share % (>=30 reviews)"), DESC)])

# ---- Page 6
kpi_row(p6, [("M60 Total Sessions", "Sessions (M60)"), ("M60b Unique Visitors", "Unique Visitors (M60b)"),
             ("M60c Page Views", "Page Views (M60c)"), ("M61 Web Conversion Rate %", "Conversion Rate (M61)", None, RED),
             ("M10 Total Orders (All Statuses)", "Tổng đơn (M10)")])
chart(p6, "v2_sessions_orders", X0, R1, CW, RH, "lineClusteredColumnComboChart",
      {"Category": [YM], "Y": [Mx("M60 Total Sessions", "Sessions")], "Y2": [Mx("M10d Orders (Web Period from 2013)", "Số đơn")]},
      "Sessions (cột) tăng gấp đôi vs Số đơn (đường) giảm một nửa — theo tháng 2013–2022", sort=[(YM, ASC)],
      colors=[(Mx("M60 Total Sessions"), CYAN), (Mx("M10d Orders (Web Period from 2013)"), RED)])
chart(p6, "v3_conv", X0, R2, 560, RH, "lineChart",
      {"Category": [YR], "Y": [Mx("M61 Web Conversion Rate %", "Conversion %")]},
      "Tỷ lệ chuyển đổi web theo năm (1.13% → 0.33%)", sort=[(YR, ASC)], labels=True,
      colors=[(Mx("M61 Web Conversion Rate %"), RED)])
chart(p6, "v4_channel", X0 + 576, R2, 700, RH, "hundredPercentStackedBarChart",
      {"Category": [YR], "Series": [C("md_channel", "channel_name", "Kênh")], "Y": [Mx("M62 Orders by Channel", "Số đơn")]},
      "Cơ cấu đơn theo kênh phát sinh qua các năm (100%)", sort=[(YR, ASC)])
chart(p6, "v5_device", X0 + 1292, R2, CW - 1292, RH, "donutChart",
      {"Category": [C("txn_sales_order", "device_type", "Thiết bị")], "Y": [Mx("M10 Total Orders (All Statuses)", "Số đơn")]},
      "Đơn theo thiết bị", labels=True)

# ---- Page 7
textbox(p7, "banner", X0, 92, CW, 44, [para(
    "⚠ Lưu ý: Dữ liệu tồn kho là chỉ báo xu hướng cuối tháng, hiện phủ 1,624 / 2,412 SKU (67.3% danh mục). "
    "Không đối chiếu trực tiếp tổng lượng bán tồn kho với doanh số đơn hàng (Q15).", 11, True, "#8A1C1C")], bg="#FDECEC")
kpi_row(p7, [("M55 Ending Stock On Hand", "Tồn cuối kỳ (M55)"), ("M54 Avg Fill Rate", "Fill Rate TB (M54)", None, GREEN),
             ("M52 Avg Sell-Through Rate", "Sell-Through TB (M52)"), ("M53 Median Cover Days", "Median Cover Days (M53)"),
             ("M51 Total Stockout Days", "Tổng ngày hết hàng (M51)", None, RED)], y=148, h=100)
_r1, _rh = 264, 392
chart(p7, "v2_trend", X0, _r1, CW, _rh, "lineChart",
      {"Category": [YM], "Y": [Mx("M54 Avg Fill Rate", "Fill Rate"), Mx("M52 Avg Sell-Through Rate", "Sell-Through")]},
      "Xu hướng Fill Rate & Sell-Through Rate theo tháng", sort=[(YM, ASC)],
      colors=[(Mx("M54 Avg Fill Rate"), GREEN), (Mx("M52 Avg Sell-Through Rate"), NAVY)])
chart(p7, "v3_cover", X0, _r1 + _rh + GAP, 820, _rh, "clusteredBarChart",
      {"Category": [C("md_product", "product_category", "Danh mục"), C("md_product", "product_segment", "Segment")],
       "Y": [Mx("M53 Median Cover Days", "Median Cover Days")]},
      "Median Cover Days theo Danh mục → Segment (không lọc outlier, C5)", sort=[(Mx("M53 Median Cover Days"), DESC)],
      labels=True, colors=[(Mx("M53 Median Cover Days"), CYAN)])
table(p7, "v4_stockout", X0 + 836, _r1 + _rh + GAP, CW - 836, _rh,
      [C("md_product", "product_sku_label", "SKU"), C("md_product", "product_category", "Danh mục"),
       Mx("M51 Total Stockout Days", "Ngày hết hàng"), Mx("M54 Avg Fill Rate", "Fill Rate"),
       Mx("M52 Avg Sell-Through Rate", "Sell-Through")],
      "SKU có tổng ngày hết hàng cao nhất", sort=[(Mx("M51 Total Stockout Days"), DESC)])

# ---- Page 8
kpi_row(p8, [("M80 Eligible Orders Missing Shipment", "Đơn hợp lệ thiếu vận đơn (Q5)", None, RED),
             ("M81 Duplicate Order-SKU Lines", "Dòng trùng cặp đơn-SKU (Q1)", None, RED),
             ("M82 Days COGS > Revenue", "Ngày COGS > Revenue", None, RED),
             ("M86 Diff Gross Sales vs sales.csv", "Lệch Gross vs sales.csv", None, GREEN),
             ("M87 Diff Net Sales vs Payments", "Lệch Net Sales vs Payments", None, GREEN),
             ("M88 Diff COGS vs sales.csv", "Lệch COGS vs sales.csv", None, GREEN)])
chart(p8, "v1_forecast", X0, R1, CW, RH, "lineChart",
      {"Category": [YM], "Y": [Mx("M70 Actual vs Forecast Revenue", "Revenue"), Mx("M70b Actual vs Forecast COGS", "COGS")]},
      "Actual Revenue & COGS 2012–2022 (sales.csv) — đường dự báo 548 ngày 2023-01-01 → 2024-07-01: CHỜ FILE MẪU (C2)",
      sort=[(YM, ASC)], colors=[(Mx("M70 Actual vs Forecast Revenue"), NAVY), (Mx("M70b Actual vs Forecast COGS"), RED)])
table(p8, "v2_recon", X0, R2, 1000, RH,
      [C("qa_reconciliation", "check_order", "#"), C("qa_reconciliation", "check_name", "Phép đối soát"),
       C("qa_reconciliation", "model_value", "Giá trị Model"), C("qa_reconciliation", "source_value", "Giá trị Nguồn"),
       C("qa_reconciliation", "difference", "Chênh lệch")],
      "Bảng đối soát tự động (toàn kỳ) — Chênh lệch phải = 0.00", sort=[(C("qa_reconciliation", "check_order"), ASC)])
table(p8, "v4_dictionary", X0 + 1016, R2, CW - 1016, RH,
      [C("qa_metric_dictionary", "metric_code", "Mã"), C("qa_metric_dictionary", "metric_name", "Chỉ số"),
       C("qa_metric_dictionary", "metric_definition", "Định nghĩa"), C("qa_metric_dictionary", "metric_benchmark", "Benchmark")],
      "Từ điển chỉ số & quy tắc nghiệp vụ", sort=[(C("qa_metric_dictionary", "metric_code"), ASC)])

THEME = {
    "name": "Fashion Fluent2",
    "dataColors": [NAVY, CYAN, GREEN, RED, AMBER, "#7A5195", GREY, "#00A3A3", "#B0BEC5", "#8D6E63"],
    "foreground": TEXT, "foregroundNeutralSecondary": GREY, "background": CARD, "backgroundLight": BG,
    "tableAccent": NAVY, "good": GREEN, "neutral": AMBER, "bad": RED, "maximum": NAVY, "center": "#9FC5E8", "minimum": "#FFFFFF",
    "textClasses": {
        "callout": {"fontSize": 26, "fontFace": "Segoe UI Semibold", "color": NAVY},
        "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TEXT},
        "header": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TEXT},
        "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": "#4B5563"},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": BORDER}}, "radius": 8}],
            "dropShadow": [{"show": True, "preset": "Custom", "position": "Outer", "color": {"solid": {"color": "#000000"}},
                            "transparency": 90, "shadowBlur": 8, "shadowDistance": 2, "shadowSpread": 0, "angle": 90}],
            "title": [{"show": True, "fontColor": {"solid": {"color": TEXT}}, "fontSize": 12, "fontFamily": "Segoe UI Semibold"}],
            "padding": [{"top": 8, "bottom": 8, "left": 12, "right": 12}],
        }},
        "page": {"*": {
            "background": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
            "outspace": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
        }},
    },
}


def build_report():
    pdir = os.path.join(RD, "pages")
    if os.path.isdir(pdir):
        shutil.rmtree(pdir)
    for page in P:
        header(page, P)
        page_json = {
            "$schema": PAGE_SCHEMA, "name": page.pid, "displayName": page.display,
            "displayOption": "FitToPage", "height": H, "width": W,
            "objects": {
                "background": [{"properties": {"color": color(BG), "transparency": num(0)}}],
                "outspace": [{"properties": {"color": color(BG), "transparency": num(0)}}],
            },
        }
        wjson(os.path.join(pdir, page.pid, "page.json"), page_json)
        for v in page.visuals:
            wjson(os.path.join(pdir, page.pid, "visuals", v["name"], "visual.json"), v)
    wjson(os.path.join(pdir, "pages.json"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.pid for p in P], "activePageName": os.environ.get("PBIP_ACTIVE_PAGE", P[0].pid)})

    # custom theme
    wjson(os.path.join(RP, "StaticResources", "RegisteredResources", "FashionFluent2.json"), THEME)
    rpath = os.path.join(RD, "report.json")
    with open(rpath, encoding="utf-8") as f:
        rep = json.load(f)
    rep["themeCollection"]["customTheme"] = {
        "name": "FashionFluent2.json",
        "reportVersionAtImport": rep["themeCollection"]["baseTheme"]["reportVersionAtImport"],
        "type": "RegisteredResources"}
    rep["resourcePackages"] = [p for p in rep["resourcePackages"] if p["name"] != "RegisteredResources"]
    rep["resourcePackages"].append({"name": "RegisteredResources", "type": "RegisteredResources",
                                    "items": [{"name": "FashionFluent2.json", "path": "FashionFluent2.json", "type": "CustomTheme"}]})
    wjson(rpath, rep)


if __name__ == "__main__":
    build_model()
    build_report()
    print(f"tables={len(TABLES)} measures={len(MEASURES)} relationships={len(RELS)} pages={len(P)} "
          f"visuals={sum(len(p.visuals) for p in P)}")
