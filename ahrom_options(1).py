# -*- coding: utf-8 -*-
import sys, re, datetime as dt, unicodedata
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HEADERS=['نماد','اعمال (تومان)','روز تا سررسید','بهترین فروش (ریال)','حجم فروش','بهترین خرید (ریال)','حجم خرید','اندازه قرارداد','قیمت پایه (تومان)','وضعیت','هزینه قرارداد','سربه‌سر','ارزش ذاتی هدف','سود هدف در سررسید','بازده هدف','ارزش ذاتی فعلی','ارزش زمانی','اسپرد %','فاصله سررسید','رتبه سناریو','بررسی قیمت','حجم لازم برای اعمال نقدی (تقریبی)']
ALIASES={
'symbol':['ticker','symbol','option_symbol','instrument_name','lval18aFC','lval30'],
'underlying':['underlying_asset_symbol','ua_symbol','underlying_symbol','ua_ticker','underlying','base_symbol','ua_name','underlying_asset'],
'strike':['strike_price','strike','exercise_price','strikePrice'],
'days':['days_to_maturity','remained_days','days_to_expiry','remaining_days','days_to_expiration'],
'ask':['ask_price','best_ask_price','sell_price','ask1','pMeOf'],
'askvol':['ask_volume','best_ask_volume','sell_volume','ask_vol','qTitMeOf'],
'bid':['bid_price','best_bid_price','buy_price','bid1','pMeDem'],
'bidvol':['bid_volume','best_bid_volume','buy_volume','bid_vol','qTitMeDem'],
'size':['contract_size','size','contractSize'],
'spot':['ua_last_price','underlying_last_price','ua_close_price','underlying_close_price','underlying_price','spot_price'],
'type':['option_type','type','optionType'],
'expiry':['end_date','expiry','expiry_date','expiration_date','maturity_date']
}
def norm(x): return unicodedata.normalize('NFKC',str(x)).replace('ي','ی').replace('ك','ک').strip()
def pick(row,key):
    for k in ALIASES[key]:
        if k in row and row[k] is not None and str(row[k]).strip() not in ('','nan','None'):
            return row[k]
    return None
def num(x):
    try:
        v=float(str(x).replace(',',''))
        return v if v==v else None
    except: return None
def make(rows=None, stamp=None, outfile='ahrom_options.xlsx', settings=None):
    w=Workbook(); s=w.active; s.title='داشبورد'; s.sheet_view.rightToLeft=True
    for row in [
        ['تحلیل سناریویی اختیار فروش اهرم — قیمت‌ها به تومان مگر ذکر ریال'],
        ['قیمت هدف اهرم (تومان)',None],
        ['افق تحلیل (روز تقویمی)',10],
        ['حداقل حجم فروش (قرارداد)',1],
        ['حداکثر اسپرد مجاز (%)',0.30],
        ['کارمزد هر قرارداد (تومان؛ دستی)',0],
        ['حداقل حجم خرید برای نمایش هشدار (قرارداد)',1],
        ['وضعیت داده',stamp or 'نمونه دستی — داده زنده نیست'],
        ['روش: بازده = (ارزش ذاتی در هدف در سررسید − هزینه خرید) / هزینه خرید.'],
        ['سررسید کمتر از افق حذف می‌شود؛ بازده روز دهم را پیش‌بینی نمی‌کند.'],
        ['رتبه فقط بر اساس بازده سناریویی؛ نه احتمال، نقدشوندگی کامل یا توصیه خرید.'],
        ['قیمت اعمال نقدی تقریبی؛ کارمزد و شرایط تسویه را جداگانه بررسی کنید.'],
        ['بهترین فروش باید مثبت باشد؛ خرید صفر یا اسپرد منفی رد می‌شود.'],
        ['برای ورود داده زنده: python ahrom_options.py --refresh (نیازمند اینترنت و کتابخانه).'],
        ['برای ورود دستی: فقط ستون‌های A:I شیت داده را ویرایش کنید.'],
        ['داده قدیمی، صف، محدودیت شبکه یا نبود فروشنده می‌تواند نتیجه را بی‌اعتبار کند.'],
        ['راهنما: ابتدا داده را تازه کنید، سپس هدف و افق را تغییر دهید.'],
        ['واحد قیمت هدف و اعمال: تومان؛ قیمت سفارش: ریال. هیچ قیمت زنده‌ای داخل نسخه اولیه نیست.'],
    ]: s.append(row)
    if settings:
        for k,v in settings.items(): s.cell(k,2,v)
    s.column_dimensions['A'].width=95; s.column_dimensions['B'].width=30
    for i in [2,3,4,5,6,7]:
        s.cell(i,2).fill=PatternFill('solid',fgColor='FFF2CC')
    s['B5'].number_format='0%'
    for row in s.iter_rows(min_row=1,max_row=17,max_col=2):
        for c in row:
            c.alignment=Alignment(horizontal='right',wrap_text=True,vertical='center')
    for i in range(1,18): s.row_dimensions[i].height=30
    s['A1'].font=Font(bold=True,size=16,color='17465C')
    for r in range(2,8): s.cell(r,1).font=Font(bold=True)
    s.freeze_panes='A2'
    d=w.create_sheet('داده'); d.sheet_view.rightToLeft=True; d.append(HEADERS)
    sample=[]
    data=rows if rows is not None else sample
    if len(data)>500: raise ValueError("بیش از ۵۰۰ قرارداد؛ فایل بازنویسی نشد.")
    for i in range(2,502):
        if i-2<len(data):
            for j,v in enumerate(data[i-2],1): d.cell(i,j,v)
        f={
        10:f'=IF(A{i}="","",IF(OR(داشبورد!$B$2<=0,داشبورد!$B$3<=0,B{i}<=0,C{i}<=0,D{i}<=0,E{i}<داشبورد!$B$4,F{i}<=0,G{i}<=0,H{i}<=0,I{i}<=0),"داده ناقص/غیرقابل خرید",IF(F{i}>D{i},"اسپرد نامعتبر",IF(C{i}<داشبورد!$B$3,"سررسید کوتاه",IF((D{i}-F{i})/D{i}>داشبورد!$B$5,"اسپرد بالا","قابل مقایسه")))))',
        11:f'=IF(J{i}="قابل مقایسه",D{i}/10*H{i}+داشبورد!$B$6,"")',
        12:f'=IF(K{i}="","",B{i}-K{i}/H{i})',
        13:f'=IF(K{i}="","",MAX(0,B{i}-داشبورد!$B$2))',
        14:f'=IF(K{i}="","",M{i}*H{i}-K{i})',
        15:f'=IF(K{i}="","",N{i}/K{i})',
        16:f'=IF(K{i}="","",MAX(0,B{i}-I{i}))',
        17:f'=IF(K{i}="","",D{i}/10-P{i})',
        18:f'=IF(OR(D{i}<=0,F{i}<=0),"",(D{i}-F{i})/D{i})',
        19:f'=IF(C{i}="","",C{i}-داشبورد!$B$3)',
        20:f'=IF(O{i}="","",COUNTIF($O$2:$O$501,">"&O{i})+1)',
        21:f'=IF(OR(A{i}="",D{i}<=0,I{i}<=0),"",IF(D{i}/10<MAX(0,B{i}-I{i}),"فروش زیر ذاتی","عادی"))',
        22:f'=IF(K{i}="","",ROUNDUP(H{i}*D{i}/10,0))'}
        for j,v in f.items(): d.cell(i,j,v)
    d.freeze_panes='B2'; d.auto_filter.ref='A1:V501'
    for j in range(1,23):
        d.column_dimensions[get_column_letter(j)].width=22
        c=d.cell(1,j); c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='17465C'); c.alignment=Alignment(wrap_text=True,horizontal='center')
    d.row_dimensions[1].height=45
    for i in range(2,502):
        for j in range(1,10):
            d.cell(i,j).fill=PatternFill('solid',fgColor='FFF2CC')
        for j in (15,18): d.cell(i,j).number_format='0.0%'
        for j in (11,14,22): d.cell(i,j).number_format='#,##0.0'
        for j in (12,13,16,17): d.cell(i,j).number_format='0.00'
    w.calculation.fullCalcOnLoad=True; w.calculation.forceFullCalc=True
    w.save(outfile)

def fetch():
    from tseopt import get_all_options_data
    df=get_all_options_data()
    if not hasattr(df,'to_dict'): raise ValueError('پاسخ منبع جدولی نیست.')
    rows=[]
    for rec in df.to_dict('records'):
        sym=norm(pick(rec,'symbol') or '')
        ua=norm(pick(rec,'underlying') or '')
        if ua!='اهرم': continue
        typ=norm(pick(rec,'type') or '')
        if not (sym.startswith('طاهرم') or typ.lower() in ('put','p','اختیار فروش','فروش')): continue
        if not sym.startswith('طاهرم'): continue
        vals=[num(pick(rec,k)) for k in ['strike','days','ask','askvol','bid','bidvol','size','spot']]
        if vals[1] is None:
            e=pick(rec,'expiry')
            try: vals[1]=(dt.date.fromisoformat(str(e)[:10])-dt.date.today()).days
            except: pass
        if any(v is None for v in vals):
            raise ValueError('ستون لازم موجود نیست؛ از تبدیل خودکار صرف نظر شد. ستون‌ها: '+', '.join(map(str,df.columns)))
        # prices from the feed are rial; workbook uses toman for strike and spot.
        vals[0]/=10; vals[7]/=10
        rows.append([sym]+vals)
    if not rows: raise ValueError('هیچ پوت اهرم با فیلدهای قابل شناسایی پیدا نشد. ستون‌ها: '+', '.join(map(str,df.columns)))
    return rows

if __name__=='__main__':
    if '--refresh' in sys.argv:
        try:
            rows=fetch()
            settings=None
            if Path('ahrom_options.xlsx').exists():
                from openpyxl import load_workbook
                old=load_workbook('ahrom_options.xlsx',read_only=True)
                settings={i:old['داشبورد'].cell(i,2).value for i in range(2,8)}
                old.close()
            make(rows,'دریافت '+dt.datetime.now().astimezone().isoformat(timespec='seconds')+' — تازگی داده منبع را جداگانه کنترل کنید',settings=settings)
            print('ahrom_options.xlsx به‌روزرسانی شد:',len(rows),'قرارداد')
        except Exception as e:
            print('دریافت ناموفق؛ فایل قبلی بازنویسی نشد:',e); sys.exit(1)
    else:
        make()
        print('فایل نمونه ساخته شد.')
