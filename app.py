from flask import Flask, request, render_template_string
app=Flask(__name__)
HTML="""<!doctype html><html lang="fa" dir="rtl"><meta name="viewport" content="width=device-width, initial-scale=1"><title>اختیار اهرم</title><style>body{font:16px sans-serif;max-width:650px;margin:auto;padding:18px;background:#eef3f8}section{background:white;padding:18px;border-radius:16px;margin:12px 0}input,select,textarea,button{box-sizing:border-box;width:100%;padding:12px;margin:5px 0 12px;font-size:16px;border:1px solid #aaa;border-radius:8px}button{background:#126b56;color:white}small{color:#555}</style><h2>داشبورد اختیار اهرم</h2><section><form method="post"><label>جهت سناریو</label><select name="direction"><option value="up" {% if direction=="up" %}selected{% endif %}>صعودی</option><option value="down" {% if direction=="down" %}selected{% endif %}>نزولی</option></select><label>قیمت هدف اهرم (تومان)</label><input type="number" name="target" value="{{target}}" required min="1"><label>داده دستی قراردادها</label><small>هر خط: نماد، نوع (call یا put)، اعمال تومان، قیمت فروش ریال، اندازه قرارداد، حجم فروش. مثال: نمونه,put,10000,50,1000,10</small><textarea name="rows" rows="5">{{raw}}</textarea><button>محاسبه و رتبه‌بندی</button></form><form method="post" action="/live"><input type="hidden" name="direction" value="{{direction}}"><input type="hidden" name="target" value="{{target}}"><button>تلاش برای دریافت داده بازار</button></form><p>{{status}}</p></section>{% for r in results %}<section><b>{{r[0]}}</b><p>بازده سناریویی: {{'%.1f'|format(r[1]*100)}}٪</p><p>سربه‌سر: {{'%.1f'|format(r[2])}} تومان</p></section>{% endfor %}<small>تحلیل فقط در سررسید، بدون کارمزد؛ داده زنده تأیید نشده و رتبه‌بندی توصیه معامله نیست.</small></html>"""
def calculate(rows,direction,target):
 out=[]
 for sym,typ,k,ask,size,vol in rows:
  k,ask,size,vol=map(float,(k,ask,size,vol))
  if min(k,ask,size,vol)<=0 or typ not in ('call','put') or (direction=='up')!=(typ=='call'): continue
  cost=ask/10*size
  intrinsic=max(0,target-k) if typ=='call' else max(0,k-target)
  out.append((sym,(intrinsic*size-cost)/cost,k+ask/10 if typ=='call' else k-ask/10))
 return sorted(out,key=lambda x:x[1],reverse=True)
@app.route('/',methods=['GET','POST'])
def home():
 direction=request.form.get('direction','up'); raw=request.form.get('rows',''); target=request.form.get('target',''); status='داده زنده تأیید نشده است.'; results=[]
 if request.method=='POST':
  try:
   rows=[tuple(x.strip() for x in line.split(',')) for line in raw.splitlines() if line.strip()]
   if not rows: raise ValueError('داده وارد نشده است.')
   results=calculate(rows,direction,float(target)); status='داده دستی؛ بدون بررسی نقدشوندگی کامل.'
  except Exception as e: status='خطا در داده: '+str(e)
 return render_template_string(HTML,direction=direction,target=target,raw=raw,status=status,results=results)
@app.post('/live')
def live():
 direction=request.form.get('direction','up'); target=request.form.get('target',''); results=[]
 try:
  from ahrom_options import fetch
  data=fetch()
  rows=[(r[0],'put' if r[0].startswith('طاهرم') else 'call',r[1],r[3],r[7],r[4]) for r in data]
  results=calculate(rows,direction,float(target))
  status='داده دریافتی؛ تازگی، واحدها و پوشش اختیار خرید تأیید نشده است.'
 except Exception as e: status='دریافت بازار ناموفق یا تأیید نشده: '+str(e)
 return render_template_string(HTML,direction=direction,target=target,raw='',status=status,results=results)
if __name__=='__main__': app.run()
