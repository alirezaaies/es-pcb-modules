"""Generate current-range BOMs and analytical checks. Never writes to altium/."""
from pathlib import Path
import csv, json, math, shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
FIG=ROOT/'figures'; SRC=ROOT/'sources'; TABLES=ROOT/'tables'
TABLES.mkdir(exist_ok=True)
POLICY=dict(added_current_min_A=2.0, added_current_fraction=.25,
            default_crest_factor=2.0, pulse_crest_factor=3.0,
            adc_specified_peak_V=.5, guarded_peak_target_V=.4,
            gain_reserve_multiplier=1.05, ct_rating_multiplier=1.5,
            external_wiring_allowance_ohm=.5, minimum_target_utilization=.90,
            filter_R_ohm=1000., filter_C_F=2.2e-9, ferrite_DCR_max_ohm=.2)
CATALOG=[dict(model='AQ-1020-FL',rated_A=20,N=1000,burden_ohm=15,max_A=40,dcr_ohm=78),
     dict(model='AQ-1020',rated_A=20,N=1000,burden_ohm=15,max_A=40,dcr_ohm=24),
     dict(model='AQ-2532',rated_A=32,N=2500,burden_ohm=25,max_A=50,dcr_ohm=130),
     dict(model='AQ-2563',rated_A=63,N=2500,burden_ohm=33,max_A=75,dcr_ohm=85),
     dict(model='AQ-25125',rated_A=125,N=2500,burden_ohm=50,max_A=150,dcr_ohm=95)]
for ct in CATALOG:
    ct.update(primary_turns_assumed=1, secondary_turns_nominal_equivalent=ct['N'],
              current_ratio_Ip_to_Is=f"{ct['N']}:1", winding_ratio_Np_to_Ns=f"1:{ct['N']}",
              ratio_status='manufacturer nominal; one primary pass', source_page=1,
              source_url='https://talema.com/wp-content/uploads/datasheets/AQ.pdf')
CTS=[ct for ct in CATALOG if ct['model']!='AQ-1020-FL']
E96=[100,102,105,107,110,113,115,118,121,124,127,130,133,137,140,143,
     147,150,154,158,162,165,169,174,178,182,187,191,196,200,205,210,
     215,221,226,232,237,243,249,255,261,267,274,280,287,294,301,309,
     316,324,332,340,348,357,365,374,383,392,402,412,422,432,442,453,
     464,475,487,499,511,523,536,549,562,576,590,604,619,634,649,665,
     681,698,715,732,750,768,787,806,825,845,866,887,909,931,953,976]
VALUES=sorted(v*10.**e for e in range(-4,4) for v in E96)
def floor_e96(x): return max(v for v in VALUES if v<=x+1e-12)
def design_current(i): return i+max(POLICY['added_current_min_A'],POLICY['added_current_fraction']*i)
def choose_ct(i_hi): return next(c for c in CTS if c['rated_A']>=POLICY['ct_rating_multiplier']*i_hi)
def calc(i,cf):
    ih=design_current(i); ct=choose_ct(ih);n=ct['N']; k=POLICY['gain_reserve_multiplier']
    choices=[]
    for g in [1,2,4,8,16]:
        rh_adc=POLICY['guarded_peak_target_V']*n/(2*g*cf*ih*k)
        rh_ct=(ct['burden_ohm']-POLICY['external_wiring_allowance_ohm'])/2
        rh=floor_e96(min(rh_adc,rh_ct))
        peak=k*g*cf*ih/n*2*rh
        choices.append((g,rh,peak))
    # Prefer the lowest gain giving at least 90% of the guarded target.
    g,rh,peak=next((c for c in choices if c[2]>=POLICY['minimum_target_utilization']*POLICY['guarded_peak_target_V']),max(choices,key=lambda x:x[2]))
    rb=2*rh
    out=dict(nominal_A=i,extended_A=ih,crest_factor=cf,ct_model=ct['model'],
             ct_rated_A=ct['rated_A'],ct_max_A=ct['max_A'],ct_ratio_N=n,
             ct_current_ratio_Ip_to_Is=ct['current_ratio_Ip_to_Is'],
             ct_winding_ratio_Np_to_Ns=ct['winding_ratio_Np_to_Ns'],
             ct_primary_turns_assumed=1,ct_secondary_turns_nominal_equivalent=n,
             ct_ratio_status=ct['ratio_status'],ct_source_page=1,
             ct_datasheet_external_burden_ohm=ct['burden_ohm'],ct_secondary_DCR_ohm=ct['dcr_ohm'],
             PGA=g,PGA_phase_code=int(round(math.log2(g))),
             Gain_register_if_equal_neutral_gain_and_voltage_G1_hex=f'0x{9*int(round(math.log2(g))):04X}',
             R35_R6_each_ohm=rh,R_burden_total_ohm=rb,
             secondary_rms_at_extended_A=ih/n,
             external_pin_peak_at_nominal_sine_V=math.sqrt(2)*i/n*rb,
             PGA_output_peak_at_nominal_sine_V=g*math.sqrt(2)*i/n*rb,
             external_pin_peak_at_extended_CF_V=cf*ih/n*rb,
             PGA_output_guarded_peak_at_extended_CF_V=peak,
             residual_ADC_margin_fraction=1-peak/POLICY['adc_specified_peak_V'],
             each_burden_power_at_extended_W=(ih/n)**2*rh,
             each_burden_power_at_CT_max_W=(ct['max_A']/n)**2*rh,
             current_filter_fc_Hz=1/(2*math.pi*(1000+rh+.2)*2.2e-9))
    # Independent inverse checks: the chosen design must meet both domains.
    assert ih<=ct['rated_A']/POLICY['ct_rating_multiplier']+1e-12
    assert rb+POLICY['external_wiring_allowance_ohm']<=ct['burden_ohm']+1e-12
    assert 1.001*rb+POLICY['external_wiring_allowance_ohm']<=ct['burden_ohm']+1e-12
    assert peak<=.4+1e-12 and cf*ih/n*rb<=.5+1e-12
    assert .5*n/(g*cf*rb*k)>=ih
    assert 4*out['each_burden_power_at_CT_max_W']<=.125
    return out

rows=[calc(i,2.) for i in range(2,51)]
pulse=[calc(i,3.) for i in range(2,51)]
generic=[]
for i in range(2,51):
    ih=design_current(i)
    x=dict(nominal_A=i,extended_A=ih,primary_turns_assumed=1,
           ratio_convention='N = Ip/Is for one primary pass; Ns nominal equivalent = N',
           CT_status='ratio-only calculation; no identified CT rating or burden validated')
    for n in [1000,1500,2000,2500]:
        for cf in [2,3]:
            x[f'Rhalf_N{n}_CF{cf}_G1_ohm']=floor_e96(.4*n/(2*cf*ih*1.05))
    generic.append(x)
def csv_write(name,data):
    with (SRC/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
csv_write('current-ranges-CF2.csv',rows);csv_write('current-ranges-CF3.csv',pulse)
csv_write('ct-models.csv',CATALOG)
csv_write('current-ranges-ratio-alternatives.csv',generic)
(SRC/'current-range-design.json').write_text(json.dumps(dict(policy=POLICY,CT_source='https://talema.com/wp-content/uploads/datasheets/AQ.pdf',catalog=CATALOG,CTs=CTS,CF2=rows,CF3=pulse),indent=2),encoding='utf-8')

def fmt(v):return f'{v:.4g}'
def lr(v):return r'\lr{'+str(v)+'}'
def table(data,mode='main'):
    s=r'\begin{center}\small\setlength{\tabcolsep}{3.5pt}\begin{tabular}{rrrrrrrrr}\toprule'+'\n'
    s+=r'\lr{$I_n$ A} & \lr{$I_H$ A} & CT & \lr{$I_{CT}$ A} & \lr{$I_p:I_s$} & PGA & \lr{$R_h$ $\Omega$} & \lr{$R_b$ $\Omega$} & \lr{$V^*_{H}$ V} \\\midrule'+'\n'
    for x in data:
        s+=' & '.join([lr(fmt(x['nominal_A'])),lr(fmt(x['extended_A'])),lr(x['ct_model']),lr(x['ct_rated_A']),lr(x['ct_current_ratio_Ip_to_Is']),lr(x['PGA']),lr(fmt(x['R35_R6_each_ohm'])),lr(fmt(x['R_burden_total_ohm'])),lr(f"{x['PGA_output_guarded_peak_at_extended_CF_V']:.4f}")])+r' \\'+'\n'
    s+=r'\bottomrule\end{tabular}\end{center}'+'\n'
    s+=r'\captext{در همهٔ سطرها: $N_p=1$؛ ستون نسبت، جریان اولیه به ثانویه است. $I_{CT}$ ظرفیت نامی CT و $R_h$ هر نیم‌بار است؛ $R_b=2R_h$. دور معادل نامی ثانویه برای نسبت‌های \lr{1000:1} و \lr{2500:1} به‌ترتیب ۱۰۰۰ و ۲۵۰۰ است.}'+'\n'
    return s
for name,data in [('2-17',rows[:16]),('18-33',rows[16:32]),('34-50',rows[32:])]:
    (TABLES/f'current-ranges-{name}.tex').write_text(table(data),encoding='utf-8')
for name,data in [('2-17',pulse[:16]),('18-33',pulse[16:32]),('34-50',pulse[32:])]:
    (TABLES/f'current-ranges-CF3-{name}.tex').write_text(table(data),encoding='utf-8')
selected=[2,5,7,10,12,15,20,25,32,40,50]
(TABLES/'current-ranges-selected.tex').write_text(table([x for x in rows if x['nominal_A'] in selected]),encoding='utf-8')
(TABLES/'current-ranges-CF3-selected.tex').write_text(table([x for x in pulse if x['nominal_A'] in selected],mode='pulse'),encoding='utf-8')
s=r'\begin{center}\small\begin{tabular}{rrrrrr}\toprule'+'\n'+r'\lr{$I_n$ A} & \lr{$I_H$ A} & \lr{$1000:1$} & \lr{$1500:1$} & \lr{$2000:1$} & \lr{$2500:1$} \\\midrule'+'\n'
for x in generic:
    if x['nominal_A'] in selected:
        s+=' & '.join(lr(fmt(x[k])) for k in ['nominal_A','extended_A','Rhalf_N1000_CF2_G1_ohm','Rhalf_N1500_CF2_G1_ohm','Rhalf_N2000_CF2_G1_ohm','Rhalf_N2500_CF2_G1_ohm'])+r' \\'+'\n'
s+=r'\bottomrule\end{tabular}\end{center}'
(TABLES/'current-ranges-ratios.tex').write_text(s,encoding='utf-8')
s=r'\begin{center}\small\setlength{\tabcolsep}{4pt}\begin{tabular}{rrrrrrrr}\toprule'+'\n'
s+=r'مدل & \lr{$I_{rated}$ A} & \lr{$I_{max}$ A} & \lr{$N_p$} & \lr{$N_s$} & \lr{$I_p:I_s$} & \lr{$R_{ref}$ $\Omega$} & \lr{$R_{DC}$ $\Omega$} \\\midrule'+'\n'
for ct in CATALOG:
    s+=' & '.join(lr(ct[k]) for k in ['model','rated_A','max_A','primary_turns_assumed','secondary_turns_nominal_equivalent','current_ratio_Ip_to_Is','burden_ohm','dcr_ohm'])+r' \\'+'\n'
s+=r'\bottomrule\end{tabular}\end{center}'+'\n'
(TABLES/'ct-models.tex').write_text(s,encoding='utf-8')

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(1,2,figsize=(9,3.4),layout='constrained')
i=np.array([x['nominal_A'] for x in rows]);ih=np.array([x['extended_A'] for x in rows])
ax[0].plot(i,ih,label='Extended measurement current',color='#176b68')
ax[0].step(i,[x['ct_rated_A'] for x in rows],where='mid',label='Selected CT rating',color='#3166a3')
ax[0].set(xlabel='Nominal range (A RMS)',ylabel='Current (A RMS)');ax[0].legend(fontsize=8)
ax[1].plot(i,[x['PGA_output_guarded_peak_at_extended_CF_V'] for x in rows],label='Extended CF=2, gain reserve included',color='#c14b30')
ax[1].plot(i,[x['PGA_output_peak_at_nominal_sine_V'] for x in rows],label='Nominal sine, after PGA',color='#176b68')
ax[1].axhline(.5,color='black',ls='--',label='Specified ADC peak')
ax[1].axhline(.4,color='#999999',ls=':');ax[1].set(xlabel='Nominal range (A RMS)',ylabel='PGA output peak (V)',ylim=(0,.55));ax[1].legend(fontsize=7)
for a in ax:a.grid(alpha=.2)
fig.savefig(FIG/'current-range-headroom.pdf');plt.close(fig)

fig,ax=plt.subplots(figsize=(10,4.2),layout='constrained');ax.set(xlim=(.3,11.5),ylim=(.25,4.2));ax.axis('off')
def wire(xs,ys):ax.plot(xs,ys,color='#192c3d',lw=1.5)
def resistor(x,y,label):
    ax.add_patch(Rectangle((x-.38,y-.13),.76,.26,edgecolor='#176b68',facecolor='white',lw=1.5,zorder=3));ax.text(x,y+.26,label,ha='center',fontsize=9)
def cap(x,y):
    wire([x,x],[y+.25,y+.06]);wire([x-.18,x+.18],[y+.06,y+.06]);wire([x-.18,x+.18],[y-.06,y-.06]);wire([x,x],[y-.06,y-.25])
ax.add_patch(Circle((1.4,2),.38,fill=False,lw=1.5));ax.annotate('',xy=(1.4,2.25),xytext=(1.4,1.75),arrowprops=dict(arrowstyle='->'));ax.text(.9,2,'Is',ha='right')
wire([1.4,1.4,10.5],[2.38,3.2,3.2]);wire([1.4,1.4,10.5],[1.62,.8,.8])
for y in [2.6,1.4]:
    ax.add_patch(Rectangle((3.65,y-.22),.3,.44,edgecolor='#176b68',facecolor='white',lw=1.5))
wire([3.8,3.8],[3.2,2.82]);wire([3.8,3.8],[2.38,1.62]);wire([3.8,3.8],[1.18,.8])
wire([3.8,10],[2,2]);wire([4.7,4.7],[2,1.85])
for yy,ww in [(1.85,.20),(1.77,.14),(1.69,.08)]:wire([4.7-ww,4.7+ww],[yy,yy])
for y in [3.2,.8]:
    resistor(6,y,'FB: A101');resistor(8,y,'1k')
    ax.plot([3.8,10],[y,y],'o',color='#192c3d',ms=3)
    wire([10,10],[y,2.85 if y>2 else 1.15]);cap(10,2.6 if y>2 else 1.4);wire([10,10],[2.35 if y>2 else 1.65,2])
ax.text(1.4,3.65,'CT secondary\nN:1, one primary turn',ha='center',fontsize=9)
ax.text(3.15,2.6,'Rhalf',ha='right',fontsize=9);ax.text(3.15,1.4,'Rhalf',ha='right',fontsize=9)
ax.text(10.55,3.2,'IAP (7)',va='center',fontsize=9);ax.text(10.55,.8,'IAN (8)',va='center',fontsize=9)
ax.text(10.55,2.6,'2.2nF',fontsize=9);ax.text(10.55,1.4,'2.2nF',fontsize=9)
ax.text(7,2.13,'Quiet analog ground',ha='center',fontsize=9)
ax.text(5.8,.32,'Permanent burden is directly across CT, before removable filters. Primary mains circuit is not shown.',ha='center',fontsize=8)
fig.savefig(FIG/'recommended-current-topology.pdf');plt.close(fig)

aqsrc=SRC/'Talema-AQ.pdf'
if not aqsrc.exists():shutil.copyfile(ROOT/'build/Talema-AQ.pdf',aqsrc)
d=pymupdf.open(aqsrc)
d[0].get_pixmap(matrix=pymupdf.Matrix(2.5,2.5),clip=pymupdf.Rect(40,340,555,480)).save(FIG/'Talema-AQ-specifications.png')
summary=dict(rows_CF2=len(rows),rows_CF3=len(pulse),all_electrical_checks_passed=True,
             max_burden_CTmax_W=max(x['each_burden_power_at_CT_max_W'] for x in rows+pulse),
             min_ADC_margin=min(x['residual_ADC_margin_fraction'] for x in rows+pulse),
             nominal_ranges=list(range(2,51)))
(SRC/'current-range-validation.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
for x in rows:
    if x['nominal_A'] in selected:print(x['nominal_A'],x['extended_A'],x['ct_model'],x['PGA'],x['R35_R6_each_ohm'],round(x['PGA_output_guarded_peak_at_extended_CF_V'],6))
