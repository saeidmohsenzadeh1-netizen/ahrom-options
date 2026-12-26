import pandas as pd
import re


def normalize(value):
    """یکسان‌سازی حروف فارسی و عربی"""
    if value is None:
        return ""

    text = str(value).strip()
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("\u200c", "").replace("‌", "")
    return text


def number(value, default=0):
    """تبدیل عدد فارسی، عربی و انگلیسی به عدد"""
    if value is None:
        return default

    text = str(value).strip()
    if not text or text.lower() in ("nan", "none", "-"):
        return default

    digits = "۰۱۲۳۴۵۶۷۸۹"
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"

    for i, digit in enumerate(digits):
        text = text.replace(digit, str(i))

    for i, digit in enumerate(arabic_digits):
        text = text.replace(digit, str(i))

    text = text.replace(",", "").replace("٬", "").replace("٫", ".")
    text = re.sub(r"[^\d.\-]", "", text)

    try:
        return float(text)
    except (ValueError, TypeError):
        return default


def find_column(df, possible_names):
    """پیدا کردن نام ستون با توجه به نام‌های احتمالی"""
    columns = {
        normalize(column).lower(): column
        for column in df.columns
    }

    for name in possible_names:
        key = normalize(name).lower()
        if key in columns:
            return columns[key]

    for normalized_name, original_name in columns.items():
        for name in possible_names:
            key = normalize(name).lower()
            if key and key in normalized_name:
                return original_name

    return None


def fetch():
    """
    دریافت قراردادهای اختیار معامله اهرم.
    خروجی هر ردیف:
    [نماد، قیمت اعمال تومان، روز باقی‌مانده،
     قیمت خرید ریال، حجم خرید، قیمت فروش ریال،
     حجم فروش، اندازه قرارداد، قیمت اهرم تومان]
    """

    try:
        import tseopt
        df = tseopt.get_all_options_data()
    except Exception as error:
        raise RuntimeError(
            "دریافت اطلاعات از سامانه بورس ناموفق بود: " + str(error)
        )

    if df is None or len(df) == 0:
        raise RuntimeError("اطلاعات قراردادها دریافت نشد.")

    if not isinstance(df, pd.DataFrame):
        df = pd.DataFrame(df)

    if df.empty:
        raise RuntimeError("جدول اطلاعات قراردادها خالی است.")

    columns = {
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
        "expiry": find_column(df, [
            "تاریخ سررسید", "سررسید", "expiry", "expiration"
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
        ]),
    }

    if columns["symbol"] is None:
        raise RuntimeError(
            "ستون نماد در اطلاعات دریافتی پیدا نشد. "
            "نام ستون‌های داده با نسخه برنامه سازگار نیست."
        )

    results = []

    for _, record in df.iterrows():
        symbol = normalize(record.get(columns["symbol"], ""))

        # فقط نمادهای موردنظر
        if symbol.startswith("طهرم"):
            option_type = "put"
        elif symbol.startswith("ضهرم"):
            option_type = "call"
        else:
            continue

        # اگر ستون دارایی پایه وجود داشته باشد، فقط اهرم پذیرفته شود
        if columns["underlying"] is not None:
            underlying = normalize(record.get(columns["underlying"], ""))
            if underlying and "اهرم" not in underlying:
                continue

        # بررسی نوع قرارداد، در صورت وجود اطلاعات نوع
        if columns["type"] is not None:
            raw_type = normalize(record.get(columns["type"], "")).lower()

            if raw_type:
                if option_type == "put":
                    valid_type = (
                        "put" in raw_type
                        or raw_type in ("p", "فروش", "اختیار فروش")
                    )
                else:
                    valid_type = (
                        "call" in raw_type
                        or raw_type in ("c", "خرید", "اختیار خرید")
                    )

                if not valid_type:
                    continue

        def get_value(column_name, default=0):
            column = columns.get(column_name)
            if column is None:
                return default
            return number(record.get(column), default)

        strike = get_value("strike")
        days = get_value("days")
        ask = get_value("ask")
        bid = get_value("bid")
        ask_volume = get_value("ask_volume")
        bid_volume = get_value("bid_volume")
        size = get_value("size", 1000)
        spot = get_value("spot")

        # اگر اندازه قرارداد در داده‌ها نبود
        if size <= 0:
            size = 1000

        # قیمت اعمال و قیمت دارایی پایه باید مشخص باشند
        if strike <= 0:
            continue

        # اگر قیمت دارایی پایه در داده‌ها نبود، مقدار صفر می‌ماند
        results.append([
            symbol,
            strike,
            days,
            ask,
            ask_volume,
            bid,
            bid_volume,
            size,
            spot
        ])

    if not results:
        raise RuntimeError(
            "قراردادی با نماد طهرم یا ضهرم برای اهرم پیدا نشد. "
            "ممکن است نام نمادها یا ستون‌های اطلاعات بورس تغییر کرده باشد."
        )

    return results
