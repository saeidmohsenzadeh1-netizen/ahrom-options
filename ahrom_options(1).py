
import pandas as pd
import re


def normalize(value):
    if value is None:
        return ""
    text = str(value).strip()
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("\u200c", "").replace("‌", "")
    return text


def number(value, default=0):
    if value is None:
        return default

    text = normalize(value)
    if not text or text.lower() in ("nan", "none", "-"):
        return default

    for i, d in enumerate("۰۱۲۳۴۵۶۷۸۹"):
        text = text.replace(d, str(i))

    for i, d in enumerate("٠١٢٣٤٥٦٧٨٩"):
        text = text.replace(d, str(i))

    text = text.replace(",", "").replace("٬", "").replace("٫", ".")
    text = re.sub(r"[^\d.\-]", "", text)

    try:
        return float(text)
    except (ValueError, TypeError):
        return default


def find_column(df, names):
    columns = {
        normalize(c).lower(): c
        for c in df.columns
    }

    for name in names:
        key = normalize(name).lower()
        if key in columns:
            return columns[key]

    for normalized, original in columns.items():
        for name in names:
            key = normalize(name).lower()
            if key and key in normalized:
                return original

    return None


def fetch():
    try:
        import tseopt
        raw = tseopt.get_all_options_data()
    except Exception as e:
        raise RuntimeError(
            "خطا در ارتباط با منبع اطلاعات بورس: " + str(e)
        )

    if raw is None:
        raise RuntimeError("منبع بورس هیچ اطلاعاتی برنگرداند.")

    try:
        df = raw.copy() if isinstance(raw, pd.DataFrame) else pd.DataFrame(raw)
    except Exception as e:
        raise RuntimeError("تبدیل اطلاعات بورس ناموفق بود: " + str(e))

    if df.empty:
        raise RuntimeError("جدول اطلاعات بورس خالی است.")

    cols = {
        "symbol": find_column(df, [
            "نماد", "نماد اختیار", "symbol", "ticker"
        ]),
        "underlying": find_column(df, [
            "نماد پایه", "دارایی پایه", "نماد دارایی پایه",
            "underlying", "underlying_symbol"
        ]),
        "strike": find_column(df, [
            "قیمت اعمال", "قیمت توافقی", "strike", "strike_price"
        ]),
        "days": find_column(df, [
            "روز مانده", "روزهای باقی مانده", "روز تا سررسید",
            "days", "days_to_maturity"
        ]),
        "ask": find_column(df, [
            "قیمت خرید", "قیمت بهترین خرید", "best_buy",
            "ask", "ask_price", "buy_price"
        ]),
        "bid": find_column(df, [
            "قیمت فروش", "قیمت بهترین فروش", "best_sell",
            "bid", "bid_price", "sell_price"
        ]),
        "ask_volume": find_column(df, [
            "حجم خرید", "حجم بهترین خرید", "ask_volume",
            "buy_volume"
        ]),
        "bid_volume": find_column(df, [
            "حجم فروش", "حجم بهترین فروش", "bid_volume",
            "sell_volume"
        ]),
        "size": find_column(df, [
            "اندازه قرارداد", "اندازه هر قرارداد",
            "تعداد دارایی پایه", "contract_size", "size"
        ]),
        "spot": find_column(df, [
            "قیمت دارایی پایه", "قیمت نماد پایه",
            "قیمت پایانی دارایی پایه", "spot",
            "underlying_price"
        ]),
        "type": find_column(df, [
            "نوع اختیار", "نوع قرارداد", "option_type",
            "type", "contract_type"
        ])
    }

    if cols["symbol"] is None:
        raise RuntimeError(
            "ستون نماد پیدا نشد. ستون‌های دریافتی: "
            + ", ".join(str(c) for c in df.columns)
        )

    results = []
    found_symbols = []

    for _, record in df.iterrows():
        symbol = normalize(record.get(cols["symbol"], ""))
        if not symbol:
            continue

        if symbol.startswith("طهرم"):
            option_type = "put"
        elif symbol.startswith("ضهرم"):
            option_type = "call"
        else:
            continue

        found_symbols.append(symbol)

        if cols["underlying"] is not None:
            underlying = normalize(record.get(cols["underlying"], ""))
            if underlying and "اهرم" not in underlying:
                continue

        if cols["type"] is not None:
            raw_type = normalize(record.get(cols["type"], "")).lower()

            if raw_type:
                if option_type == "put":
                    valid = (
                        "put" in raw_type
                        or raw_type in ("p", "فروش", "اختیار فروش")
                    )
                else:
                    valid = (
                        "call" in raw_type
                        or raw_type in ("c", "خرید", "اختیار خرید")
                    )

                if not valid:
                    continue

        def get(name, default=0):
            column = cols[name]
            if column is None:
                return default
            return number(record.get(column), default)

        strike = get("strike")
        if strike <= 0:
            continue

        size = get("size", 1000)
        if size <= 0:
            size = 1000

        results.append([
            symbol,
            strike,
            get("days"),
            get("ask"),
            get("ask_volume"),
            get("bid"),
            get("bid_volume"),
            size,
            get("spot")
        ])

    if not results:
        raise RuntimeError(
            "اطلاعات دریافت شد اما قرارداد قابل استفاده پیدا نشد. "
            "تعداد کل ردیف‌ها: "
            + str(len(df))
            + " | نمادهای طهرم/ضهرم پیدا شده: "
            + str(found_symbols[:20])
            + " | ستون‌ها: "
            + ", ".join(str(c) for c in df.columns)
        )

    return results
