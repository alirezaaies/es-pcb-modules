"""Photo derivatives and conditional calculations for the component-level review."""
from pathlib import Path
import json, math, csv
from PIL import Image, ImageOps
import pymupdf
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]; REPO=ROOT.parents[1]
FIG=ROOT/'figures'
def photo(name,box,out,maxsize=(1600,1600),rotate=0):
    im=ImageOps.exif_transpose(Image.open(REPO/'docs/images'/name))
    print(name,im.size)
    im=im.crop(box)
    if rotate: im=im.rotate(rotate,expand=True)
    im.thumbnail(maxsize)
    im.save(FIG/out,quality=94)

# Exif-normalized originals are portrait in this source set.
photo('20261028_122206.jpg',(800,2050,2030,3110),'pt-label.jpg')
photo('20261028_122150.jpg',(1100,1400,2220,2700),'ct-label.jpg')
photo('20261028_122056.jpg',(150,1560,2930,3470),'board-primary.jpg')
photo('20261028_122218.jpg',(300,1860,1830,3500),'pt-side.jpg',rotate=90)

catpath=ROOT/'sources/Efiter-E3016-catalog-page-30.pdf'
cat=pymupdf.open(catpath if catpath.exists() else ROOT/'build/Efiter-Catalog-2025.pdf')
idx=0 if len(cat)==1 else 29
cat[idx].get_pixmap(matrix=pymupdf.Matrix(2.5,2.5),clip=pymupdf.Rect(22,183,332,347)).save(FIG/'efiter-e3016000-table.png')
# Keep only the relevant manufacturer page rather than a 284-page catalog.
if not catpath.exists():
    one=pymupdf.open();one.insert_pdf(cat,from_page=idx,to_page=idx);one.save(catpath)
bead=pymupdf.open(ROOT/'sources/HongyeX-EBMS-series.pdf')
bead[23].get_pixmap(matrix=pymupdf.Matrix(2.8,2.8),clip=pymupdf.Rect(48,222,555,414)).save(FIG/'ferrite-spec-table.png')
bead[26].get_pixmap(matrix=pymupdf.Matrix(2.8,2.8),clip=pymupdf.Rect(48,452,258,686)).save(FIG/'ferrite-A101-curve.png')

N=1500;rb=24.8
vals={
 'CT_ratio_status':'unconfirmed user estimate, no ratio visible in photos',
 'CT_assumed_N':N,'CT_burden_ohm':rb,
 'CT_sine_FS_A_G1':.5*N/(math.sqrt(2)*rb),
 'CT_sine_0p4V_A_G1':.4*N/(math.sqrt(2)*rb),
 'CT_20A_sine_peak_V':math.sqrt(2)*20/N*rb,
 'CT_20A_CF2_peak_V':2*20/N*rb,
 'CT_12A_secondary_rms_A':12/N,
 'CT_12A_sine_peak_V':math.sqrt(2)*12/N*rb,
 'CT_12A_CF2_peak_V':2*12/N*rb,
 'CT_12A_sine_peak_G2_V':2*math.sqrt(2)*12/N*rb,
 'ferrite_part_number':'EBMS201209A101',
 'ferrite_Z_100MHz_ohm':100,
 'ferrite_DCR_max_ohm':.2,
 'ferrite_each_resistive_drop_12A_Vrms':12/N*.2,
 'ferrite_each_resistive_loss_12A_W':(12/N)**2*.2,
 'PT_model':'HR DIEMEN E3016000',
 'PT_catalog_no_load_ratio':1.7,
 'PT_nominal_Vrms':6,'PT_no_load_est_Vrms':10.2,
 'PT_no_load_253V_est_Vrms':11.22,
 'PT_divider_33k_G1_peak_at230':math.sqrt(2)*10.2/34,
 'PT_divider_33k_G1_peak_at253':math.sqrt(2)*11.22/34,
 'PT_divider_47k_G1_peak_at253':math.sqrt(2)*11.22/48,
 'PT_divider_56k_G1_peak_at253':math.sqrt(2)*11.22/57,
 'PT_divider_current_at10p2V_A':10.2/34000,
 'PT_R36_power_at10p2V_W':(10.2/34000)**2*33000,
 'PT_R38_power_at10p2V_W':(.3)**2/1000,
 'PT_no_load_sine_ADC_limit_primary_V':.5*34/math.sqrt(2)*230/10.2,
 'CT_ratio_test_m10_I0p5A_burden_Vrms':10*.5/N*rb,
}
(ROOT/'sources/component-detail-calculations.json').write_text(json.dumps(vals,indent=2),encoding='utf-8')
rows=[{'CT_model':'CT-008','CT_ratio_status':'unconfirmed user estimate',
       'CT_assumed_current_ratio_Ip_to_Is':'1500:1','CT_primary_turns_assumed':1,
       'CT_secondary_turns_equivalent_assumed':N,'burden_total_ohm':rb,
       'I_primary_rms_A':i,'I_secondary_rms_A':i/N,'V_diff_rms_V':i/N*rb,'V_diff_sine_peak_V':math.sqrt(2)*i/N*rb} for i in [1,5,10,12,15,16,20,25,32,40]]
with (ROOT/'sources/CT-N1500-scenarios.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,2,figsize=(9,3.4),layout='constrained')
i=np.linspace(0,40,400)
for cf,color in [(math.sqrt(2),'#176b68'),(2,'#c14b30')]:
    axs[0].plot(i,cf*i/N*rb,label=f'Crest factor = {cf:.3g}',color=color)
axs[0].axhline(.5,color='black',ls='--',label='Specified ADC input, G=1')
axs[0].set(xlabel='Primary current (A RMS)',ylabel='Differential input peak (V)',title='Conditional CT ratio: 1500:1');axs[0].legend(fontsize=7)
v=np.linspace(190,270,300)
for r,color in [(33000,'#c14b30'),(47000,'#176b68'),(56000,'#3166a3')]:
    axs[1].plot(v,np.sqrt(2)*10.2*(v/230)*1000/(r+1000),label=f'R36 = {r/1000:g}k',color=color)
axs[1].axhline(.5,color='black',ls='--')
axs[1].axvline(253,color='#999999',ls=':')
axs[1].set(xlabel='Primary voltage (V RMS)',ylabel='Voltage input peak (V)',title='PT: 1.7 x 6V no-load estimate, G=1');axs[1].legend(fontsize=8)
for ax in axs: ax.grid(alpha=.2)
fig.savefig(FIG/'detail-headroom.pdf');plt.close(fig)
print(json.dumps(vals,indent=2))
