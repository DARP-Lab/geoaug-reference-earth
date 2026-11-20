#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from geoaug_v8.config import load_config
from geoaug_v8.generator import _surface_geometry

FIG=ROOT/'outputs'/'report_figures_v8'; FIG.mkdir(parents=True,exist_ok=True)
BROOT=ROOT/'outputs'/'quick_validation_npy'/'buzios'/'Buzios_3x3km_v8_quick_validation'
SROOT=ROOT/'outputs'/'quick_validation_npy'/'seal'/'SEAL_5x5km_v8_quick_validation'


def ensure_quick_validation_data():
    if BROOT.exists() and SROOT.exists():
        return
    subprocess.run([
        sys.executable, str(ROOT/'scripts/run_v8_npy.py'),
        '--scenario','all','--profile','quick','--stage','all',
        '--output', str(ROOT/'outputs/quick_validation_npy'),
        '--z-chunk','24','--xy-block','16'
    ], check=True, cwd=ROOT)
    for scenario, model in [
        ('buzios', BROOT), ('seal', SROOT)
    ]:
        subprocess.run([
            sys.executable, str(ROOT/'scripts/validate_v8_npy.py'), str(model),
            '--output', str(ROOT/'outputs/quick_validation_npy'/scenario/'validation_v8_npy.json')
        ], check=True, cwd=ROOT)


def load(root,path): return np.load(root/(path+'.npy'),mmap_mode='r',allow_pickle=False)

def seismic_norm(a):
    f=np.abs(a[np.isfinite(a)]); vmax=max(float(np.percentile(f,99)),1e-9); return TwoSlopeNorm(vmin=-vmax,vcenter=0,vmax=vmax)

def architecture_figure():
    # Two-level causal diagram: the central geological state feeds both
    # exported candidate-model inputs and the independent truth operator.
    fig, ax = plt.subplots(figsize=(11.2, 6.2))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

    def box(x, y, w, h, text, fc='#F7F9FB', ec='#667788', fs=9.4, lw=1.2):
        patch = FancyBboxPatch((x-w/2, y-h/2), w, h,
                               boxstyle='round,pad=0.012,rounding_size=0.012',
                               linewidth=lw, edgecolor=ec, facecolor=fc)
        ax.add_patch(patch)
        ax.text(x, y, text, ha='center', va='center', fontsize=fs, linespacing=1.15)
        return (x, y, w, h)

    def arrow(a, b, color='#4A5A68', lw=1.5, style='-|>'):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=11,
                                     linewidth=lw, color=color, shrinkA=4, shrinkB=4))

    # Top row: geological causality.
    b1 = box(0.15, 0.80, 0.22, 0.13, 'Regional geology\n& stratigraphy')
    b2 = box(0.50, 0.80, 0.22, 0.13, 'Facies &\ndepositional elements')
    b3 = box(0.85, 0.80, 0.26, 0.15, 'Causal petrophysical state\nmineralogy + pores + fluids\n+ diagenesis / frame')
    arrow((0.27,0.80),(0.38,0.80)); arrow((0.62,0.80),(0.71,0.80))

    # Branch from the causal state.
    b4 = box(0.30, 0.48, 0.27, 0.14, 'Exported RPM / DEM inputs\nK/G/rho matrix & fluids\npore fractions + aspect ratios', fc='#EDF5FB')
    b5 = box(0.70, 0.48, 0.27, 0.14, 'Independent truth operator\nKdry, Gdry, Ksat, rho_sat\nVp, Vs', fc='#F3F2FA')
    arrow((0.82,0.72),(0.38,0.55)); arrow((0.86,0.72),(0.72,0.55))

    b6 = box(0.24, 0.20, 0.30, 0.13, 'Candidate rock-physics models\nDEM / soft-sand / constant-cement', fc='#FFF7EB')
    b7 = box(0.55, 0.20, 0.18, 0.13, 'Predictions\nKdry, Gdry, Vp, Vs', fc='#FFF7EB')
    b8 = box(0.84, 0.20, 0.22, 0.13, 'Exact Zoeppritz PP\nPS01-PS05 + FULL', fc='#EEF7F0')
    arrow((0.30,0.40),(0.25,0.28)); arrow((0.39,0.20),(0.45,0.20))
    arrow((0.70,0.40),(0.81,0.28))

    # Dashed comparison: predictions are scored against independent truth.
    ax.add_patch(FancyArrowPatch((0.62,0.22),(0.70,0.40), arrowstyle='-|>',
                                 mutation_scale=10, linewidth=1.3, linestyle='--',
                                 color='#9A5A2D', shrinkA=4, shrinkB=4))
    ax.text(0.66, 0.31, 'score / compare', fontsize=8.7, color='#7A4A25',
            ha='center', va='center', rotation=40)

    ax.text(0.5, 0.045,
            'Candidate models use only exported causal inputs; ground truth remains independent and is reserved for validation/scoring.',
            ha='center', va='center', fontsize=9.5, fontweight='bold')
    p = FIG/'architecture_v8.png'
    fig.savefig(p, dpi=210, bbox_inches='tight', pad_inches=0.10)
    plt.close(fig)
    return p

def full_resolution_surfaces():
    fig,axes=plt.subplots(1,2,figsize=(11,4.3))
    for ax,scenario,cfgfile,title in [(axes[0],'buzios','buzios_3x3km.json','Búzios 3 x 3 km'),(axes[1],'seal','seal_5x5km.json','SEAL 5 x 5 km')]:
        cfg=load_config(ROOT/'configs'/cfgfile,'full'); rng=np.random.default_rng(cfg.seed); x,y,top,base,aux=_surface_geometry(cfg,rng)
        im=ax.imshow(top.T,origin='lower',extent=[x[0],x[-1],y[0],y[-1]],aspect='equal'); ax.set_title(title); ax.set_xlabel('X (m)'); ax.set_ylabel('Y (m)'); fig.colorbar(im,ax=ax,label='Top TVDSS (m)')
    fig.tight_layout(); p=FIG/'full_resolution_surfaces.png'; fig.savefig(p,dpi=190); plt.close(fig); return p

def crossplots():
    fig,axes=plt.subplots(2,4,figsize=(12.2,7.0))
    rng=np.random.default_rng(77)
    for row,root,scenario in [(0,BROOT,'Búzios quick validation'),(1,SROOT,'SEAL quick validation')]:
        mask=load(root,'geology/reservoir_mask').astype(bool); idx=np.flatnonzero(mask.ravel()); idx=rng.choice(idx,size=min(40000,len(idx)),replace=False)
        def samp(path): return np.asarray(load(root,path)).ravel()[idx]
        phi=samp('pore_system/phi'); vp=samp('truth/Vp'); vs=samp('truth/Vs'); rho=samp('truth/rho_sat'); fac=samp('geology/facies')
        axes[row,0].scatter(phi,vp,s=2,c=fac,alpha=.25); axes[row,0].set_xlabel('Porosity'); axes[row,0].set_ylabel('Vp (m/s)'); axes[row,0].set_title(f'{scenario}: phi vs Vp')
        axes[row,1].scatter(phi,vs,s=2,c=fac,alpha=.25); axes[row,1].set_xlabel('Porosity'); axes[row,1].set_ylabel('Vs (m/s)'); axes[row,1].set_title(f'{scenario}: phi vs Vs')
        axes[row,2].scatter(phi,rho,s=2,c=fac,alpha=.25); axes[row,2].set_xlabel('Porosity'); axes[row,2].set_ylabel('rho_sat (kg/m3)'); axes[row,2].set_title(f'{scenario}: phi vs density')
        if row==0:
            x=samp('mineralogy/dolomite'); y=samp('rpm_inputs/rho_matrix'); axes[row,3].set_xlabel('Dolomite fraction'); axes[row,3].set_ylabel('rho_matrix (kg/m3)'); axes[row,3].set_title('Heavier mineralogy -> denser matrix')
        else:
            x=samp('diagenesis/cement_fraction'); y=samp('truth/Kdry')/1e9; axes[row,3].set_xlabel('Cement fraction'); axes[row,3].set_ylabel('Kdry (GPa)'); axes[row,3].set_title('Cementation -> frame stiffening')
        axes[row,3].scatter(x,y,s=2,c=fac,alpha=.25)
    fig.tight_layout(); p=FIG/'causal_crossplots.png'; fig.savefig(p,dpi=190); plt.close(fig); return p

def seismic_sections():
    fig,axes=plt.subplots(1,2,figsize=(11,4.7))
    for ax,root,title in [(axes[0],BROOT,'Búzios quick validation FULL'),(axes[1],SROOT,'SEAL quick validation FULL')]:
        a=load(root,'seismic/time/FULL'); x=load(root,'coordinates/x_m'); t=load(root,'seismic/time/twt_s')*1000; sec=np.asarray(a[:,a.shape[1]//2,:]).T
        im=ax.imshow(sec,origin='upper',aspect='auto',extent=[x[0],x[-1],t[-1],t[0]],cmap='seismic',norm=seismic_norm(sec)); ax.set_xlabel('X (m)'); ax.set_ylabel('TWT (ms)'); ax.set_title(title); fig.colorbar(im,ax=ax,label='Relative amplitude')
    fig.tight_layout(); p=FIG/'seismic_full_quick_validation.png'; fig.savefig(p,dpi=190); plt.close(fig); return p

def scaled(path,w,h):
    img=Image(str(path)); img._restrictSize(w*cm,h*cm); return img

def table(rows,widths):
    cell = ParagraphStyle('table_cell_en', fontName='Helvetica', fontSize=8.0, leading=9.6, spaceAfter=0, spaceBefore=0)
    head = ParagraphStyle('table_head_en', parent=cell, fontName='Helvetica-Bold')
    wrapped=[]
    for ir,row in enumerate(rows):
        style=head if ir==0 else cell
        wrapped.append([Paragraph(str(value),style) for value in row])
    t=Table(wrapped,colWidths=[w*cm for w in widths])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E8EDF3')),('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#7B8794')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    return t

def build():
    # Prefer packaged QA figures and summary to rebuild documentation quickly.
    # If they are unavailable, regenerate the reduced-grid quick-validation data.
    summary_path = ROOT/'outputs/V8_QUICK_VALIDATION_SUMMARY.json'
    arch = FIG/'architecture_v8.png'
    surf = FIG/'full_resolution_surfaces.png'
    cross = FIG/'causal_crossplots.png'
    seis = FIG/'seismic_full_quick_validation.png'
    needed = (arch, surf, cross, seis, summary_path)
    if not all(path.exists() for path in needed):
        ensure_quick_validation_data()
        arch=architecture_figure(); surf=full_resolution_surfaces(); cross=crossplots(); seis=seismic_sections()
        bv=json.loads((ROOT/'outputs/quick_validation_npy/buzios/validation_v8_npy.json').read_text())
        sv=json.loads((ROOT/'outputs/quick_validation_npy/seal/validation_v8_npy.json').read_text())
    else:
        summary=json.loads(summary_path.read_text(encoding='utf-8'))
        scenarios=summary.get('scenarios', summary)
        bv=scenarios['buzios']; sv=scenarios['seal']
    styles=getSampleStyleSheet(); title=ParagraphStyle('t',parent=styles['Title'],fontSize=20,leading=24,textColor=colors.HexColor('#17324D'),alignment=TA_CENTER); sub=ParagraphStyle('s',parent=styles['Normal'],fontSize=10.5,leading=14,alignment=TA_CENTER); h1=ParagraphStyle('h1',parent=styles['Heading1'],fontSize=14.5,leading=18,textColor=colors.HexColor('#17324D')); body=ParagraphStyle('b',parent=styles['BodyText'],fontSize=9.2,leading=12.5); cap=ParagraphStyle('c',parent=styles['BodyText'],fontName='Helvetica-Oblique',fontSize=8.1,leading=10)
    out=ROOT/'docs/GeoAug_Benchmark_v8_Design_and_User_Guide.pdf'; doc=SimpleDocTemplate(str(out),pagesize=A4,leftMargin=1.5*cm,rightMargin=1.5*cm,topMargin=1.3*cm,bottomMargin=1.3*cm,title='GeoAug Benchmark v8',author='DeepLab - Laboratorio de Geofisica, Instituto de Geociencias, Unicamp')
    story=[]
    logos=[]
    for p,w in [(ROOT/'assets'/'deeplab.png',4.4),(ROOT/'assets'/'ig_unicamp.png',4.4),(ROOT/'assets'/'unicamp.png',4.1)]:
        logos.append(scaled(p,w,1.25) if p.exists() else Paragraph('',body))
    lt=Table([logos],colWidths=[5.2*cm]*3); lt.setStyle(TableStyle([('ALIGN',(0,0),(-1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'MIDDLE')]))
    story += [lt,Spacer(1,.5*cm),Paragraph('GeoAug Benchmark v8',title),Paragraph('Integrated regional 3D geological-geophysical benchmark',title),Paragraph('Búzios 3 x 3 km and SEAL 5 x 5 km - release-candidate architecture for physics-model, data-augmentation and OOD experiments',sub),Spacer(1,.45*cm),table([['Project','Data Augmentation Vinculado a Modelos de Física de Rochas'],['Laboratory','DeepLab - Laboratório de Geofísica, Instituto de Geociências, Unicamp'],['Full-resolution grids','Búzios: 151 x 151 x 0.30 m vertical sampling; SEAL: 251 x 251 x 0.30 m vertical sampling'],['Causal sequence','Regional geology & stratigraphy -> facies/depositional elements -> mineralogy + pore system + fluids + diagenesis/frame -> elastic properties -> seismic'],['Outputs','Causal RPM inputs + independent truth + PS01-PS05 + FULL stack in TWT and depth-aligned']], [3.4,12.0]),Spacer(1,.6*cm),Paragraph('Synthetic analogues only; not reconstructions of proprietary field geometry.',sub),PageBreak()]
    story += [Paragraph('1. Architecture and rationale',h1),Paragraph('v8 implements an explicit causal sequence: regional geology and stratigraphy -> facies and depositional elements -> mineralogy + pore system + porosity + fluids + diagenesis/frame -> elastic properties -> seismic. The geological/petrophysical state is therefore the single source of truth, and all downstream elastic and seismic quantities are consequences of that state.',body),scaled(arch,16.4,7.2),Paragraph('Figure 1. Causal architecture. Candidate DEM and other rock-physics models operate on exported causal inputs and are compared with a deliberately independent truth operator.',cap),Paragraph('This design prevents the benchmark from degenerating into independent random volumes. For example, within comparable facies, increasing porosity lowers density and velocity; increasing dolomite raises carbonate matrix density; cementation stiffens the siliciclastic frame; and gas lowers the effective fluid bulk modulus.',body),PageBreak()]
    story += [Paragraph('2. Regional geology',h1),Paragraph('Correlation lengths, channel widths, lobe dimensions and structural wavelengths are specified in metres. The full-resolution regional grids cover 3 x 3 km for Búzios and 5 x 5 km for SEAL, with geological features defined consistently in physical coordinates.',body),scaled(surf,16.2,7.0),Paragraph('Figure 2. Top surfaces of the full-resolution regional domains.',cap),table([['Scenario','Extent','Lateral grid','dx=dy','dz','Native property domain'],['Búzios','3 x 3 km','151 x 151','20 m','0.30 m','TVDSS depth'],['SEAL','5 x 5 km','251 x 251','20 m','0.30 m','TVDSS depth']], [2.2,2.6,2.7,2.1,1.8,4.2]),PageBreak()]
    story += [Paragraph('3. Inputs available to benchmark users',h1),Paragraph('The model exposes all quantities required to formulate DEM and alternative rock-physics forward models on the same 0.30-m grid.',body),table([['Group','Key volumes','Benchmark role'],['Pore system','phi; 3 pore fractions; 3 aspect-ratio volumes; critical_phi','DEM-ready inputs'],['Matrix','Kmatrix, Gmatrix, rho_matrix + explicit mineral fractions','RPM inputs'],['Fluids','Sw, So, Sg, Kfluid, rho_fluid','Fluid substitution inputs'],['Búzios state','diagenesis_index, cementation_index','Carbonate frame conditioning'],['SEAL state','compaction_index, cement_fraction, stress_index','Siliciclastic frame conditioning'],['Truth','Kdry, Gdry, Ksat, rho_sat, Vp, Vs, Ip, Is, Vp/Vs','Scoring targets only']], [2.5,8.2,4.7]),Spacer(1,.3*cm),Paragraph('The candidate model must not use the /truth group during prediction. This separation is explicit in the file structure and in the RPM inputs guide.',body),PageBreak()]
    story += [Paragraph('4. Cross-property physical consistency',h1),Paragraph('The quick-validation implementation tests use the same causal engine as full resolution but a reduced lateral grid for fast QA. The crossplots below show the expected relationships emerging from common causal inputs.',body),scaled(cross,16.4,10.5),Paragraph('Figure 3. v8 quick validation crossplots. Colors indicate facies classes.',cap),PageBreak()]
    story += [Paragraph('5. Seismic products',h1),Paragraph('Seismic is generated from Vp, Vs and density through exact Zoeppritz PP modelling. Five overlapping partial stacks and one directly modelled FULL stack (0-40 degrees) are written in TWT. Noisy stacks are also mapped back to depth for direct comparison with pseudowells and ground truth.',body),scaled(seis,16.4,7.2),Paragraph('Figure 4. Reduced-grid quick-validation FULL-stack sections using the required blue-white-red seismic amplitude convention.',cap),Paragraph('FULL is not the arithmetic mean of the partial stacks, so overlap regions are not double-counted.',body),PageBreak()]
    story += [Paragraph('6. Automated validation',h1),table([['Gate / metric','Búzios quick validation','SEAL quick validation'],['Overall status',bv['status'],sv['status']],['Mineral closure max error',f"{bv['metrics']['mineral_closure_max_abs_error']:.2e}",f"{sv['metrics']['mineral_closure_max_abs_error']:.2e}"],['Fluid closure max error',f"{bv['metrics']['fluid_closure_max_abs_error']:.2e}",f"{sv['metrics']['fluid_closure_max_abs_error']:.2e}"],['Pore closure max error',f"{bv['metrics']['pore_closure_max_abs_error']:.2e}",f"{sv['metrics']['pore_closure_max_abs_error']:.2e}"],['Median within-facies corr(phi,Vp)',f"{bv['metrics']['median_within_facies_corr_phi_vp']:.3f}",f"{sv['metrics']['median_within_facies_corr_phi_vp']:.3f}"],['Median within-facies corr(phi,rho)',f"{bv['metrics']['median_within_facies_corr_phi_rho']:.3f}",f"{sv['metrics']['median_within_facies_corr_phi_rho']:.3f}"],['Scenario-specific',f"corr(dolomite,rho_matrix)={bv['metrics']['corr_dolomite_rho_matrix']:.3f}",f"corr(cement,Kdry)={sv['metrics']['corr_cement_Kdry']:.3f}; corr(Sg,Kfluid)={sv['metrics']['corr_Sg_Kfluid']:.3f}"],['Seismic products','PS01-PS05 + FULL','PS01-PS05 + FULL']], [6.0,4.7,4.7]),Spacer(1,.4*cm),Paragraph('Validation is conditional as well as algebraic: it checks mineral/fluid/pore closure, mass balance, elastic reconstruction, pore aspect-ratio ordering and scenario-specific causal relationships.',body),PageBreak()]
    story += [Paragraph('7. Full-resolution model generation and storage',h1),Paragraph('The recommended full-resolution backend is the organized NPY directory tree. It is intentionally transparent: every 3-D input or target is one NPY volume in a named group. This avoids the large single-file write overhead encountered by HDF5 on regional grids.',body),table([['Command','Purpose'],['python scripts/run_v8_npy.py --scenario all --profile full --stage all','Generate both full regional models'],['python scripts/validate_v8_npy.py MODEL_ROOT --output validation_v8.json','Run physical validation'],['run_v8_full_models.sh','One-command Linux/macOS generation + validation'],['run_v8_full_models.bat','One-command Windows generation + validation']], [9.4,6.0]),Spacer(1,.3*cm),Paragraph('An HDF5 backend remains available for reduced-grid quick-validation tests and compact demonstrations. The two backends implement the same causal model.',body),PageBreak()]
    story += [Paragraph('8. Recommended benchmark use',h1),Paragraph('A first controlled experiment should feed the same v8 causal inputs into DEM, soft-sand and constant-cement alternatives, then compare Kdry/Gdry and the resulting saturated Vp/Vs/rho against /truth. Well-based training splits and spatial ID/OOD regions can then be imposed on top of the common regional truth.',body),Paragraph('The key methodological rule is that model selection and hyperparameter tuning must use only the training region/wells; the OOD truth remains blind until final scoring.',body),Paragraph('v8 is therefore designed to support both forward-modelling comparison and later inverse-modelling experiments without changing the underlying geological state.',body),Spacer(1,.5*cm),Paragraph('Detailed variable definitions, limitations and reproducibility instructions are provided in the accompanying Markdown documentation.',sub)]
    doc.build(story); print(out)

if __name__=='__main__': build()
