import sys, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
D=sys.argv[1]
p=pd.read_csv(f'{D}/2026-12-01_ssi_with_and_without_cot_daily.csv',parse_dates=['date']).set_index('date')
r=p.loc['2025-12-01':]
fig,ax=plt.subplots(figsize=(9,3.6))
ax.plot(r.index,r.ssi_5y_pct_today,label='SSI today (COT in the sum)',color='#1f4e79',lw=1.4)
ax.plot(r.index,r.ssi_5y_pct_without_cot,label='SSI without COT (Layer 1 + 2 only)',color='#c55a11',lw=1.4)
ax.axhline(20,color='grey',ls='--',lw=0.8); ax.text(r.index[2],21.5,'long signal line (20th pct)',fontsize=7,color='grey')
ax.set_ylabel('5-year percentile'); ax.set_ylim(0,100); ax.legend(fontsize=8,loc='upper left'); ax.grid(alpha=.3)
ax.set_title('SSI 5-year percentile, last 12 months',fontsize=10)
fig.tight_layout(); fig.savefig(f'{D}/chart_ssi_with_without_cot.png',dpi=160)
ss=getSampleStyleSheet(); B=ss['BodyText']; B.fontSize=9; B.leading=12
H=ss['Heading2']; H.fontSize=12
def T(data,w=None):
    t=Table(data,colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('FONTSIZE',(0,0),(-1,-1),8),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dfe7f1')),
        ('GRID',(0,0),(-1,-1),0.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
doc=SimpleDocTemplate(f'{D}/2026-12-01 MindWealth SSI - COT in Layer 3 decision data.pdf',pagesize=A4,
    leftMargin=36,rightMargin=36,topMargin=36,bottomMargin=36,title='1 December 2026 MindWealth SSI COT in Layer 3 decision data')
s=[]
s.append(Paragraph('MindWealth SSI: keep COT in the sum, or use it only to block a signal?',ss['Title']))
s.append(Paragraph('<b>1 December 2026</b> (prepared 1 Dec 2026, dev engine; closes to 30 Nov, the 1 Dec row is from during the US session)',B))
s.append(Spacer(1,6))
s.append(Paragraph('<b>The question.</b> SSI = 40% Layer 1 (AAII, NAAIM, put/call, CNN) + 35% Layer 2 (McClellan, new highs/lows, HYG/LQD, VIX/VIX3M, % above 200DMA) + 25% Layer 3 (positioning: COT fast money, COT real money, real minus fast, CTA estimate RBSA). Option A: keep Layer 3 in the sum (today). Option B: take it out of the sum and let it only block a long when positioning is crowded.',B))
s.append(Paragraph('<b>Method.</b> Today\'s engine replayed day by day on 2,997 business days, 2015 to 1 Dec 2026 (it reproduces the stored values, e.g. 20 Nov -0.756, 8.0th pct). "Without COT" = Layer 1 and 2 reweighted 40:35. Forward S&amp;P 500 returns from Yahoo closes. Daily file attached.',B))
s.append(Paragraph('1. Right now COT is what holds SSI up',H))
rec=p.loc['2026-11-17':,['ssi_5y_pct_today','ssi_5y_pct_without_cot','layer1_sentiment_contrib','layer2_breadth_vol_credit_contrib','layer3_positioning_contrib']]
data=[['Date','SSI pct today','SSI pct without COT','L1 contrib','L2 contrib','L3 contrib']]
for d,x in rec.iterrows(): data.append([d.strftime('%d %b'),f'{x.iloc[0]:.1f}',f'{x.iloc[1]:.1f}',f'{x.iloc[2]:+.3f}',f'{x.iloc[3]:+.3f}',f'{x.iloc[4]:+.3f}'])
s.append(T(data))
s.append(Paragraph('Negative = fear (contrarian long). Layers 1 and 2 are on the fear side; Layer 3 is the only layer pushing the other way (+0.17 to +0.19 since 20 Nov, mostly COT fast money +0.31 and real minus fast +0.36; real money -0.18; CTA +0.23). On 24 to 26 Nov SSI was the 25th to 29th pct with COT and the 15th to 17th without, so the long signal (20th pct) would have been ON without COT. Today: 48.7th with, 27.9th without.',B))
s.append(Image(f'{D}/chart_ssi_with_without_cot.png',width=520,height=208))
s.append(PageBreak())
s.append(Paragraph('2. Does Layer 3 predict the S&amp;P?',H))
data=[['Input (Fridays, n=597)','1w','4w','8w','12w','26w'],
 ['Layer 1 sentiment','+0.05','+0.10','+0.14','+0.14','+0.06'],
 ['Layer 2 breadth/vol/credit','+0.11','+0.13','+0.16','+0.14','+0.12'],
 ['Layer 3 positioning','-0.02','-0.04','-0.03','-0.01','+0.11'],
 ['  COT fast money','-0.03','-0.02','+0.01','+0.02','+0.17'],
 ['  COT real money','0.00','+0.01','+0.01','+0.04','+0.12'],
 ['  COT real minus fast','0.00','-0.02','-0.03','-0.01','+0.09'],
 ['  CTA estimate (RBSA)','+0.03','-0.01','-0.06','-0.11','-0.18'],
 ['SSI today (sum)','+0.08','+0.12','+0.16','+0.16','+0.15'],
 ['SSI without COT','+0.08','+0.12','+0.15','+0.15','+0.08']]
s.append(T(data))
s.append(Paragraph('Rank correlation of each reading with the forward S&amp;P return, sign set so + means the contrarian reading worked. Layers 1 and 2 work at 4 to 12 weeks. Layer 3 is zero from 1 to 12 weeks. At 26 weeks it shows +0.11 (fast money +0.17), but that is not stable: year by year the Layer 3 26-week correlation is negative in 8 of 12 years (2015-2026) and positive only in 2016, 2021, 2022 and 2024.',B))
s.append(Paragraph('3. What it does to the long signal',H))
data=[['Design (long when 5y pct &lt;= 20)','Episodes','4w up / avg','12w up / avg','26w up / avg'],
 ['Base, all days','-','66.7% / +0.94%','74.0% / +2.85%','76.8% / +6.11%'],
 ['A. Today: COT in the sum','32','74% / +1.66%','67% / +2.80%','77% / +6.14%'],
 ['B1. COT out of the sum','27','73% / +1.50%','62% / +2.77%','77% / +6.84%'],
 ['B2. COT out, blocks when Layer 3 &gt;= 80th pct','29','71% / +1.42%','64% / +2.70%','75% / +6.38%'],
 ['A2. COT in, also blocks at 80th pct','35','71% / +1.23%','67% / +2.54%','76% / +5.64%']]
s.append(T([[Paragraph(c,B) for c in row] for row in data],[190,50,90,90,90]))
s.append(Paragraph('Episodes = first day after a 28-day gap. Matured episodes: 26 to 34 per design. No design is clearly better: the differences are 1 to 5 episodes. Taking COT out does not lose anything measurable, and the veto at the 80th pct does not add anything. An earlier test (23 to 25 Nov) of the "Layer 1 strategic + Layer 2 timing gate + Layer 3 as a veto" design gave 14 episodes, 79% up at 4w and 12w and +6.26% at 12w vs 66.5% / 73.0% / +2.94% base; that design also uses the Layer 2 gate, which this page does not test.',B))
s.append(Paragraph('4. In short',H))
s.append(Paragraph('(1) COT in the sum is the main reason SSI reads neutral today (49th) instead of near the long line (28th), and it kept the long signal off on 24 to 26 Nov. (2) Over 2015-2026 COT has no measurable link to the S&amp;P at 1 to 12 weeks; the 26-week figure is not stable by year. (3) On past long signals, keeping or removing COT changes results by a few episodes only. So the choice changes today\'s reading more than it changes the history. Decision needed: A keep COT in the sum, or B use it only to block a long when positioning is crowded (Layer 3 at or above its 80th pct).',B))
s.append(Paragraph('<i>Caveats: thresholds as live (20th pct long). Small samples (26 to 34 episodes). COT history is weekly (Tuesday positions, Friday release). Dev engine; prod still runs the 20 Aug code.</i>',B))
doc.build(s); print('ok')
