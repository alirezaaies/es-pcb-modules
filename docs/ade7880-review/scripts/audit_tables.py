"""Independent numerical and CSV/TeX consistency audit; no design-file writes."""
from pathlib import Path
from decimal import Decimal, getcontext
import csv, json, math, re

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'sources'
getcontext().prec=40
D=lambda x:Decimal(str(x))
def read(name):
    with (SRC/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def close(a,b):
    assert abs(D(a)-D(b))<=max(D('1e-12'),abs(D(b))*D('1e-12')),(a,b)

# Transcribed from the manufacturer's first-page table, visually checked.
reference={
 'AQ-1020-FL':(20,1000,15,40,78),
 'AQ-1020':(20,1000,15,40,24),
 'AQ-2532':(32,2500,25,50,130),
 'AQ-2563':(63,2500,33,75,85),
 'AQ-25125':(125,2500,50,150,95)}
catalog=read('ct-models.csv')
assert len(catalog)==len(reference)
for c in catalog:
    assert tuple(int(c[k]) for k in ['rated_A','N','burden_ohm','max_A','dcr_ohm'])==reference[c['model']]
    assert c['primary_turns_assumed']=='1'
    assert c['secondary_turns_nominal_equivalent']==c['N']
    assert c['current_ratio_Ip_to_Is']==c['N']+':1'
    assert c['winding_ratio_Np_to_Ns']=='1:'+c['N']
    assert c['source_page']=='1'

selected=[2,5,7,10,12,15,20,25,32,40,50]
table_rows=0
allrows=[]
for cf in [2,3]:
    rows=read(f'current-ranges-CF{cf}.csv')
    assert [int(x['nominal_A']) for x in rows]==list(range(2,51))
    for x in rows:
        i=D(x['nominal_A']);ih=i+max(D(2),i/D(4))
        close(x['extended_A'],ih)
        close(x['crest_factor'],cf)
        rated,n,burden,maximum,dcr=reference[x['ct_model']]
        assert x['ct_model']!='AQ-1020-FL'
        assert rated>=D('1.5')*ih
        assert x['ct_current_ratio_Ip_to_Is']==f'{n}:1'
        assert x['ct_primary_turns_assumed']=='1'
        assert int(x['ct_secondary_turns_nominal_equivalent'])==n
        assert int(x['ct_ratio_N'])==n
        assert 'manufacturer nominal' in x['ct_ratio_status']
        for k,v in [('ct_rated_A',rated),('ct_max_A',maximum),('ct_secondary_DCR_ohm',dcr),('ct_datasheet_external_burden_ohm',burden)]:close(x[k],v)
        rh=D(x['R35_R6_each_ohm']);rb=2*rh;g=D(x['PGA'])
        close(x['R_burden_total_ohm'],rb)
        close(x['secondary_rms_at_extended_A'],ih/n)
        close(x['external_pin_peak_at_nominal_sine_V'],D(2).sqrt()*i/n*rb)
        close(x['PGA_output_peak_at_nominal_sine_V'],g*D(2).sqrt()*i/n*rb)
        close(x['external_pin_peak_at_extended_CF_V'],D(cf)*ih/n*rb)
        peak=D('1.05')*g*cf*ih/n*rb
        close(x['PGA_output_guarded_peak_at_extended_CF_V'],peak)
        close(x['residual_ADC_margin_fraction'],1-peak/D('.5'))
        close(x['each_burden_power_at_extended_W'],(ih/n)**2*rh)
        close(x['each_burden_power_at_CT_max_W'],(D(maximum)/n)**2*rh)
        assert peak<=D('.4')+D('1e-14')
        assert D('1.001')*rb+D('.5')<=burden
        assert 4*(D(maximum)/n)**2*rh<=D('.125')
        assert int(x['PGA_phase_code'])=={1:0,2:1,4:2,8:3,16:4}[int(g)]
        assert x['Gain_register_if_equal_neutral_gain_and_voltage_G1_hex']==f"0x{9*int(x['PGA_phase_code']):04X}"
    groups=[('2-17',rows[:16]),('18-33',rows[16:32]),('34-50',rows[32:]),('selected',[x for x in rows if int(x['nominal_A']) in selected])]
    for name,data in groups:
        path=ROOT/'tables'/f"current-ranges-{'CF3-' if cf==3 else ''}{name}.tex"
        actual=[line.split(' & ') for line in path.read_text(encoding='utf-8').splitlines() if line.startswith(r'\lr{') and 'AQ-' in line]
        assert len(actual)==len(data),(path,len(actual),len(data))
        for cells,x in zip(actual,data):
            expected=[f"{float(x['nominal_A']):.4g}",f"{float(x['extended_A']):.4g}",x['ct_model'],x['ct_rated_A'],x['ct_current_ratio_Ip_to_Is'],x['PGA'],f"{float(x['R35_R6_each_ohm']):.4g}",f"{float(x['R_burden_total_ohm']):.4g}",f"{float(x['PGA_output_guarded_peak_at_extended_CF_V']):.4f}"]
            assert [re.match(r'\\lr\{([^}]+)\}',c).group(1) for c in cells]==expected,path
        table_rows+=len(data)
    allrows.extend(rows)

generic=read('current-ranges-ratio-alternatives.csv')
assert len(generic)==49
generic_cases=0
for x in generic:
    assert x['primary_turns_assumed']=='1'
    for n in [1000,1500,2000,2500]:
        for cf in [2,3]:
            rh=D(x[f'Rhalf_N{n}_CF{cf}_G1_ohm'])
            assert 2*rh*D(cf)*D(x['extended_A'])*D('1.05')/n<=D('.4')+D('1e-14')
            generic_cases+=1
generic_tex=(ROOT/'tables/current-ranges-ratios.tex').read_text(encoding='utf-8')
generic_lines=[line for line in generic_tex.splitlines() if line.startswith(r'\lr{') and r'$I_n$' not in line]
generic_selected=[x for x in generic if int(x['nominal_A']) in selected]
assert len(generic_lines)==len(generic_selected)
for line,x in zip(generic_lines,generic_selected):
    expected=[f"{float(x[k]):.4g}" for k in ['nominal_A','extended_A','Rhalf_N1000_CF2_G1_ohm','Rhalf_N1500_CF2_G1_ohm','Rhalf_N2000_CF2_G1_ohm','Rhalf_N2500_CF2_G1_ohm']]
    assert re.findall(r'\\lr\{([^}]+)\}',line)==expected
catalog_tex=(ROOT/'tables/ct-models.tex').read_text(encoding='utf-8')
catalog_lines=[line for line in catalog_tex.splitlines() if 'AQ-' in line]
assert len(catalog_lines)==len(catalog)
for line,x in zip(catalog_lines,catalog):
    assert re.findall(r'\\lr\{([^}]+)\}',line)==[x[k] for k in ['model','rated_A','max_A','primary_turns_assumed','secondary_turns_nominal_equivalent','current_ratio_Ip_to_Is','burden_ohm','dcr_ohm']]
conditional=read('CT-N1500-scenarios.csv')
for x in conditional:
    assert x['CT_assumed_current_ratio_Ip_to_Is']=='1500:1'
    assert x['CT_primary_turns_assumed']=='1'
    assert 'unconfirmed' in x['CT_ratio_status']
    i=D(x['I_primary_rms_A'])
    close(x['I_secondary_rms_A'],i/1500)
    close(x['V_diff_rms_V'],i/1500*D('24.8'))
    close(x['V_diff_sine_peak_V'],D(2).sqrt()*i/1500*D('24.8'))
filters=read('filter-calculations.csv')
for x in filters:
    r=float(x['R_ohm']);c=float(x['C_F'])
    close(x['fc_Hz'],1/(2*math.pi*r*c))
    for f in [50,60,2800,1024000]:
        close(x[f'mag_dB_{f}'],-10*math.log10(1+(2*math.pi*f*r*c)**2))
        close(x[f'phase_deg_{f}'],-math.degrees(math.atan(2*math.pi*f*r*c)))

# Independently check rounded numerical cells in the retained analysis tables.
report=(ROOT/'report.tex').read_text(encoding='utf-8')
pt_cells=re.findall(r'\\lr\{([\d.]+) V rms\} & \\lr\{([\d.]+) mV\}',report)
assert len(pt_cells)==7
for secondary,millivolts in pt_cells:
    assert abs(D(millivolts)-D(2).sqrt()*D(secondary)/34*1000)<=D('.05')
ct_cells=re.findall(r'\\lr\{([\d.]+) A rms\} & \\lr\{Vdiff=([\d.]+) mV rms\}.*?\\lr\{([\d.]+) mV peak\}',report)
assert len(ct_cells)==3
for amps,mvrms,mvpeak in ct_cells:
    rms=D(amps)/1500*D('24.8')*1000
    assert abs(D(mvrms)-rms)<=D('.05')
    assert abs(D(mvpeak)-rms*D(2).sqrt())<=D('.05')
filter_block=report.split(r'\begin{tabular}{rrrr}')[1].split(r'\end{tabular}')[0]
filter_cells=[re.findall(r'& \\lr\{(-?[\d.]+)\}',line) for line in filter_block.splitlines() if re.search(r'& \\lr\{[\d.-]+\}',line)]
assert len(filter_cells)==4
for actual,x in zip(filter_cells,filters[:4]):
    expected=[float(x['fc_Hz'])/1000,float(x['mag_dB_2800']),float(x['mag_dB_1024000'])]
    for a,b in zip(actual,expected):
        tolerance=.5*10**(-len(a.split('.')[1]))
        assert abs(float(a)-b)<=tolerance,(a,b)
detail=(ROOT/'component-detail.tex').read_text(encoding='utf-8')
headroom=detail.split(r'\begin{tabularx}{\linewidth}{p{43mm}p{36mm}X}')[1].split(r'\end{tabularx}')[0]
actual_peaks=re.findall(r'& \\lr\{([\d.]+) V\}',headroom)
expected_peaks=[math.sqrt(2)*12/1500*24.8,2*12/1500*24.8,math.sqrt(2)*16/1500*24.8,math.sqrt(2)*20/1500*24.8,2*20/1500*24.8,math.sqrt(2)*32/1500*24.8,math.sqrt(2)*10.2/34,math.sqrt(2)*11.22/34,math.sqrt(2)*11.22/48]
assert len(actual_peaks)==len(expected_peaks)
for a,b in zip(actual_peaks,expected_peaks):assert abs(float(a)-b)<=.0005
table_inventory={}
for name in ['report.tex','component-detail.tex','ferrite-detail.tex','current-range-guide.tex']:
    table_inventory[name]=len(re.findall(r'\\begin\{tabular(?:x)?\}',(ROOT/name).read_text(encoding='utf-8')))
table_inventory['generated_tables']=len(list((ROOT/'tables').glob('*.tex')))

result=dict(version='1.3',passed=True,manufacturer_models_checked=len(catalog),
 current_range_cases_checked=len(allrows),printed_current_range_rows_checked=table_rows,
 generic_ADC_cases_checked=generic_cases,conditional_CT_scenarios_checked=len(conditional),
 filter_cases_checked=len(filters),
 retained_numeric_table_cells_checked=len(pt_cells)*2+len(ct_cells)*3+len(filter_cells)*3+len(actual_peaks),
 table_inventory=table_inventory,
 minimum_ADC_margin=min(float(x['residual_ADC_margin_fraction']) for x in allrows),
 maximum_half_burden_CTmax_power_W=max(float(x['each_burden_power_at_CT_max_W']) for x in allrows),
 scope='Decimal recalculation, model/ratio/turn metadata, CSV-to-TeX cell comparison; source table checked visually. Hardware accuracy not validated.')
(SRC/'table-audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
