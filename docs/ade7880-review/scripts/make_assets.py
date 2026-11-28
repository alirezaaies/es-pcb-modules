"""Reproducible figures and first-order calculations; never writes to altium/."""
from pathlib import Path
import csv, json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
FIG = ROOT / 'figures'
FIG.mkdir(exist_ok=True)
im = Image.open(REPO / 'docs/images/altium-ade7889.PNG')
for name, box in {
    'phase-a': (12, 401, 582, 554),
    'current-a': (20, 409, 337, 547),
    'voltage-a': (330, 409, 580, 547),
    'neutral': (12, 245, 582, 393),
    'support': (600, 274, 891, 648),
    'clock-reset': (670, 498, 851, 647),
    'ic-pins': (606, 32, 887, 244),
}.items():
    im.crop(box).save(FIG / f'{name}.png')
# New, legible one-phase source supersedes the small crops, without editing it.
hi = Image.open(REPO/'docs/images/high-resolution.PNG')
hi.crop((12,14,1372,354)).save(FIG/'phase-a.png')
hi.crop((12,14,745,355)).save(FIG/'current-a.png')
hi.crop((756,30,1372,330)).save(FIG/'voltage-a.png')
doc = pymupdf.open(REPO / 'datasheets/ADE7880.pdf')
doc[17].get_pixmap(matrix=pymupdf.Matrix(2.5,2.5),
                  clip=pymupdf.Rect(128,75,462,373)).save(FIG/'rev-a-test.png')

C=2.2e-9
rcases = {'Rev A: 1k / 10n': (1000,10e-9),
          'Rev C: 1k / 2.2n': (1000,C),
          'Image current, with half burden': (112.4,C),
          'Image voltage: 33k || 1k': (33000/34,C),
          'Suggested current: 1k + 12.4': (1012.4,C)}
rows=[]
for name,(r,c) in rcases.items():
    fc=1/(2*math.pi*r*c)
    row={'case':name,'R_ohm':r,'C_F':c,'fc_Hz':fc}
    for f in [50,60,2800,1024000]:
        h=1/(1+1j*2*math.pi*f*r*c)
        row[f'mag_dB_{f}']=20*math.log10(abs(h))
        row[f'phase_deg_{f}']=math.degrees(np.angle(h))
    rows.append(row)
with (ROOT/'sources/filter-calculations.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
colors=['#78909c','#176b68','#c14b30','#3166a3','#9a6f20']
f=np.geomspace(20,2e6,1500)
fig,axs=plt.subplots(2,1,figsize=(9,6),sharex=True,layout='constrained')
for (name,(r,c)),color in zip(rcases.items(),colors):
    h=1/(1+1j*2*np.pi*f*r*c)
    axs[0].semilogx(f,20*np.log10(abs(h)),label=name,color=color)
    axs[1].semilogx(f,np.angle(h,deg=True),color=color)
for ax in axs:
    ax.axvline(2800,color='#999999',ls=':',lw=1)
    ax.axvline(1024000,color='#555555',ls='--',lw=1)
    ax.grid(True,which='both',alpha=.18)
axs[0].set(ylabel='Magnitude (dB)',ylim=(-46,1));axs[0].legend(fontsize=8,loc='lower left')
axs[1].set(ylabel='Phase (degree)',xlabel='Frequency (Hz)',ylim=(-95,1))
fig.savefig(FIG/'filter-response.pdf');plt.close(fig)

freqs=np.linspace(40,2800,600)
hi=1/(1+1j*2*np.pi*freqs*112.4*C)
hv=1/(1+1j*2*np.pi*freqs*(33000/34)*C)
d=np.angle(hv)-np.angle(hi)
fig,axs=plt.subplots(1,2,figsize=(9,3.1),layout='constrained')
axs[0].plot(freqs,np.degrees(d),color='#176b68')
axs[0].set(xlabel='Frequency (Hz)',ylabel='Voltage phase - current phase (degree)')
for pf,color in [(1,'#3166a3'),(.5,'#c14b30')]:
    phi=math.acos(pf)
    error=(abs(hi)*abs(hv)*np.cos(phi+d)/pf-1)*100
    axs[1].plot(freqs,error,label=f'PF = {pf}',color=color)
axs[1].set(xlabel='Frequency (Hz)',ylabel='Power error of RC pair (%)');axs[1].legend()
for ax in axs: ax.grid(alpha=.2)
fig.savefig(FIG/'phase-power-error.pdf');plt.close(fig)

summary={
 'assumptions':['G=1','sinusoidal inputs for RMS examples','ideal CT/PT','Fr low-frequency impedance negligible','ADC input impedance infinite','nominal R/C; no transformer phase or digital ADC response'],
 'burden_ohm':24.8,
 'CT_N1500_unconfirmed_I_FS_RMS_A':.5*1500/(math.sqrt(2)*24.8),
 'CT_N1500_unconfirmed_I_40A_peak_V':math.sqrt(2)*40/1500*24.8,
 'PT_6Vrms_ADC_peak_V':math.sqrt(2)*6/34,
 'PT_12Vrms_ADC_peak_V':math.sqrt(2)*12/34,
 'PT_secondary_max_rms_at_ADC_0p5V':.5*34/math.sqrt(2),
 'phase_delta_50_deg':math.degrees(np.angle(1/(1+1j*2*np.pi*50*(33000/34)*C))-np.angle(1/(1+1j*2*np.pi*50*112.4*C)))
}
summary['phase_only_error_50Hz_PF0p5_percent']=(math.cos(math.pi/3+math.radians(summary['phase_delta_50_deg']))/.5-1)*100
(ROOT/'sources/calculation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
for row in rows: print(row)
