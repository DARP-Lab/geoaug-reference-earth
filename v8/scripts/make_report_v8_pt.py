#!/usr/bin/env python3
from __future__ import annotations

import json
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from geoaug_v8.config import load_config
from geoaug_v8.generator import _surface_geometry

FIG = ROOT/'outputs'/'report_figures_v8_pt'
FIG.mkdir(parents=True, exist_ok=True)
BROOT = ROOT/'outputs'/'quick_validation_npy'/'buzios'/'Buzios_3x3km_v8_quick_validation'
SROOT = ROOT/'outputs'/'quick_validation_npy'/'seal'/'SEAL_5x5km_v8_quick_validation'

DEEPLAB = ROOT/'assets'/'deeplab.png'
IG = ROOT/'assets'/'ig_unicamp.png'
UNICAMP = ROOT/'assets'/'unicamp.png'


def load(root, path):
    return np.load(root/(path+'.npy'), mmap_mode='r', allow_pickle=False)


def seismic_norm(a):
    f = np.abs(a[np.isfinite(a)])
    vmax = max(float(np.percentile(f, 99)), 1e-9)
    return TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)


def architecture_figure():
    fig, ax = plt.subplots(figsize=(11.2, 6.2))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

    def box(x, y, w, h, text, fc='#F7F9FB', ec='#667788', fs=9.2, lw=1.2):
        patch = FancyBboxPatch((x-w/2, y-h/2), w, h,
                               boxstyle='round,pad=0.012,rounding_size=0.012',
                               linewidth=lw, edgecolor=ec, facecolor=fc)
        ax.add_patch(patch)
        ax.text(x, y, text, ha='center', va='center', fontsize=fs, linespacing=1.13)
        return (x, y, w, h)

    def arrow(a, b, color='#4A5A68', lw=1.5, style='-|>'):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=11,
                                     linewidth=lw, color=color, shrinkA=4, shrinkB=4))

    box(0.15, 0.80, 0.22, 0.13, 'Geologia regional\ne estratigrafia')
    box(0.50, 0.80, 0.22, 0.13, 'Fácies e elementos\ndeposicionais')
    box(0.85, 0.80, 0.26, 0.15, 'Estado petrofísico causal\nmineralogia + poros + fluidos\n+ diagênese / frame')
    arrow((0.27,0.80),(0.38,0.80)); arrow((0.62,0.80),(0.71,0.80))

    box(0.30, 0.48, 0.27, 0.14, 'Inputs RPM / DEM exportados\nK/G/rho da matriz e fluidos\nfrações de poros + aspect ratios', fc='#EDF5FB')
    box(0.70, 0.48, 0.27, 0.14, 'Operador independente de verdade\nKdry, Gdry, Ksat, rho_sat\nVp, Vs', fc='#F3F2FA')
    arrow((0.82,0.72),(0.38,0.55)); arrow((0.86,0.72),(0.72,0.55))

    box(0.24, 0.20, 0.30, 0.13, 'Modelos candidatos de física de rochas\nDEM / soft-sand / constant-cement', fc='#FFF7EB')
    box(0.55, 0.20, 0.18, 0.13, 'Predições\nKdry, Gdry, Vp, Vs', fc='#FFF7EB')
    box(0.84, 0.20, 0.22, 0.13, 'Zoeppritz PP exato\nPS01-PS05 + FULL', fc='#EEF7F0')
    arrow((0.30,0.40),(0.25,0.28)); arrow((0.39,0.20),(0.45,0.20)); arrow((0.70,0.40),(0.81,0.28))

    ax.add_patch(FancyArrowPatch((0.62,0.22),(0.70,0.40), arrowstyle='-|>',
                                 mutation_scale=10, linewidth=1.3, linestyle='--',
                                 color='#9A5A2D', shrinkA=4, shrinkB=4))
    ax.text(0.66, 0.31, 'avaliar / comparar', fontsize=8.7, color='#7A4A25',
            ha='center', va='center', rotation=40)
    ax.text(0.5, 0.045,
            'Os modelos candidatos usam apenas os inputs causais exportados; a verdade de referência permanece independente e é reservada à validação/avaliação.',
            ha='center', va='center', fontsize=9.1, fontweight='bold')
    p = FIG/'architecture_v8_pt.png'
    fig.savefig(p, dpi=210, bbox_inches='tight', pad_inches=0.10)
    plt.close(fig)
    return p


def full_resolution_surfaces():
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    for ax, cfgfile, title in [
        (axes[0], 'buzios_3x3km.json', 'Búzios 3 x 3 km'),
        (axes[1], 'seal_5x5km.json', 'SEAL 5 x 5 km')]:
        cfg = load_config(ROOT/'configs'/cfgfile, 'full')
        rng = np.random.default_rng(cfg.seed)
        x, y, top, base, aux = _surface_geometry(cfg, rng)
        im = ax.imshow(top.T, origin='lower', extent=[x[0], x[-1], y[0], y[-1]], aspect='equal')
        ax.set_title(title); ax.set_xlabel('X (m)'); ax.set_ylabel('Y (m)')
        fig.colorbar(im, ax=ax, label='Topo TVDSS (m)')
    fig.tight_layout()
    p = FIG/'full_resolution_surfaces_pt.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    return p


def crossplots():
    fig, axes = plt.subplots(2, 4, figsize=(14.2, 7.0))
    rng = np.random.default_rng(77)
    for row, root, scenario in [(0, BROOT, 'Búzios - validação rápida'), (1, SROOT, 'SEAL - validação rápida')]:
        mask = load(root, 'geology/reservoir_mask').astype(bool)
        idx = np.flatnonzero(mask.ravel())
        idx = rng.choice(idx, size=min(40000, len(idx)), replace=False)
        def samp(path): return np.asarray(load(root, path)).ravel()[idx]
        phi = samp('pore_system/phi'); vp = samp('truth/Vp'); vs = samp('truth/Vs'); rho = samp('truth/rho_sat'); fac = samp('geology/facies')
        axes[row,0].scatter(phi, vp, s=2, c=fac, alpha=.25)
        axes[row,0].set_xlabel('Porosidade'); axes[row,0].set_ylabel('Vp (m/s)'); axes[row,0].set_title(f'{scenario}: phi vs Vp')
        axes[row,1].scatter(phi, vs, s=2, c=fac, alpha=.25)
        axes[row,1].set_xlabel('Porosidade'); axes[row,1].set_ylabel('Vs (m/s)'); axes[row,1].set_title(f'{scenario}: phi vs Vs')
        axes[row,2].scatter(phi, rho, s=2, c=fac, alpha=.25)
        axes[row,2].set_xlabel('Porosidade'); axes[row,2].set_ylabel('rho_sat (kg/m3)'); axes[row,2].set_title(f'{scenario}: phi vs densidade')
        if row == 0:
            x = samp('mineralogy/dolomite'); y = samp('rpm_inputs/rho_matrix')
            axes[row,3].set_xlabel('Fração de dolomita'); axes[row,3].set_ylabel('rho_matrix (kg/m3)'); axes[row,3].set_title('Dolomita -> matriz mais densa')
        else:
            x = samp('diagenesis/cement_fraction'); y = samp('truth/Kdry')/1e9
            axes[row,3].set_xlabel('Fração de cimento'); axes[row,3].set_ylabel('Kdry (GPa)'); axes[row,3].set_title('Cimentação -> frame mais rígido')
        axes[row,3].scatter(x, y, s=2, c=fac, alpha=.25)
    fig.tight_layout()
    p = FIG/'causal_crossplots_pt.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    return p


def seismic_sections():
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7))
    for ax, root, title in [
        (axes[0], BROOT, 'Búzios - validação rápida FULL'),
        (axes[1], SROOT, 'SEAL - validação rápida FULL')]:
        a = load(root, 'seismic/time/FULL')
        x = load(root, 'coordinates/x_m')
        t = load(root, 'seismic/time/twt_s')*1000
        sec = np.asarray(a[:, a.shape[1]//2, :]).T
        im = ax.imshow(sec, origin='upper', aspect='auto', extent=[x[0],x[-1],t[-1],t[0]], cmap='seismic', norm=seismic_norm(sec))
        ax.set_xlabel('X (m)'); ax.set_ylabel('TWT (ms)'); ax.set_title(title)
        fig.colorbar(im, ax=ax, label='Amplitude relativa')
    fig.tight_layout()
    p = FIG/'seismic_full_quick_validation_pt.png'
    fig.savefig(p, dpi=190)
    plt.close(fig)
    return p


def scaled(path, w, h):
    img = Image(str(path)); img._restrictSize(w*cm, h*cm); return img


def table(rows, widths):
    cell = ParagraphStyle('table_cell_pt', fontName='Helvetica', fontSize=8.0, leading=9.6, spaceAfter=0, spaceBefore=0)
    head = ParagraphStyle('table_head_pt', parent=cell, fontName='Helvetica-Bold')
    wrapped = []
    for ir, row in enumerate(rows):
        style = head if ir == 0 else cell
        wrapped.append([Paragraph(str(value), style) for value in row])
    t = Table(wrapped, colWidths=[w*cm for w in widths])
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E8EDF3')),
        ('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#7B8794')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),
        ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    return t


def build():
    arch = architecture_figure(); surf = full_resolution_surfaces(); cross = crossplots(); seis = seismic_sections()
    bv = json.loads((ROOT/'outputs/quick_validation_npy/buzios/validation_v8_npy.json').read_text())
    sv = json.loads((ROOT/'outputs/quick_validation_npy/seal/validation_v8_npy.json').read_text())
    real_cal = json.loads((ROOT/'outputs/evidence/buzios_real_log_calibration/buzios_real_log_calibration.json').read_text())
    real_cross = ROOT/'outputs/evidence/buzios_real_log_calibration/buzios_real_vs_v8_crossplots.png'

    styles = getSampleStyleSheet()
    title = ParagraphStyle('t', parent=styles['Title'], fontSize=20, leading=24, textColor=colors.HexColor('#17324D'), alignment=TA_CENTER)
    sub = ParagraphStyle('s', parent=styles['Normal'], fontSize=10.5, leading=14, alignment=TA_CENTER)
    h1 = ParagraphStyle('h1', parent=styles['Heading1'], fontSize=14.5, leading=18, textColor=colors.HexColor('#17324D'))
    body = ParagraphStyle('b', parent=styles['BodyText'], fontSize=9.2, leading=12.5)
    cap = ParagraphStyle('c', parent=styles['BodyText'], fontName='Helvetica-Oblique', fontSize=8.1, leading=10)

    out = ROOT/'docs/GeoAug_Benchmark_v8_Guia_de_Projeto_e_Usuario_PT.pdf'
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=1.5*cm, rightMargin=1.5*cm,
                            topMargin=1.3*cm, bottomMargin=1.3*cm,
                            title='GeoAug Benchmark v8 - Guia de Projeto e do Usuário',
                            author='DeepLab - Laboratorio de Geofisica, Instituto de Geociencias, Unicamp')
    story = []
    logos = []
    for p,w in [(DEEPLAB,4.4),(IG,4.4),(UNICAMP,4.1)]:
        logos.append(scaled(p,w,1.25) if p.exists() else Paragraph('', body))
    lt = Table([logos], colWidths=[5.2*cm]*3)
    lt.setStyle(TableStyle([('ALIGN',(0,0),(-1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'MIDDLE')]))

    story += [
        lt, Spacer(1,.5*cm),
        Paragraph('GeoAug Benchmark v8', title),
        Paragraph('Benchmark regional 3D integrado de geologia, petrofísica, física de rochas e sísmica', title),
        Paragraph('Búzios 3 x 3 km e SEAL 5 x 5 km - versão definitiva para experimentos de modelos físicos, data augmentation e OOD', sub),
        Spacer(1,.45*cm),
        table([
            ['Projeto','Data Augmentation Vinculado a Modelos de Física de Rochas'],
            ['Laboratório','DeepLab - Laboratório de Geofísica, Instituto de Geociências, Unicamp'],
            ['Grades em resolução completa','Búzios: 151 x 151, amostragem vertical de 0,30 m; SEAL: 251 x 251, amostragem vertical de 0,30 m'],
            ['Sequência causal','Geologia regional e estratigrafia -> fácies/elementos deposicionais -> mineralogia + sistema poroso + fluidos + diagênese/frame -> propriedades elásticas -> sísmica'],
            ['Saídas','Inputs causais de RPM + verdade independente + PS01-PS05 + stack FULL em TWT e alinhado em profundidade']],
            [3.4,12.0]),
        Spacer(1,.6*cm),
        Paragraph('Análogos sintéticos; não são reconstruções da geometria proprietária dos campos reais.', sub),
        PageBreak()]

    story += [
        Paragraph('1. Arquitetura e justificativa', h1),
        Paragraph('A v8 implementa uma sequência causal explícita: geologia regional e estratigrafia -> fácies e elementos deposicionais -> mineralogia + sistema poroso + porosidade + fluidos + diagênese/frame -> propriedades elásticas -> sísmica. As propriedades são condicionadas por probabilidades contínuas de fácies, enquanto o rótulo discreto é mantido para interpretação. Isso preserva tendências geológicas sem criar ilhas artificiais nos crossplots.', body),
        scaled(arch,16.4,7.2),
        Paragraph('Figura 1. Arquitetura causal. Modelos candidatos DEM e outros modelos de física de rochas operam sobre os inputs causais exportados e são comparados com um operador de verdade deliberadamente independente.', cap),
        Paragraph('Esse desenho impede que o benchmark se reduza a volumes aleatórios independentes. Por exemplo, dentro de fácies comparáveis, o aumento da porosidade reduz densidade e velocidade; o aumento de dolomita eleva a densidade da matriz carbonática; a cimentação enrijece o frame siliciclástico; e o gás reduz o módulo volumétrico efetivo do fluido.', body),
        PageBreak()]

    story += [
        Paragraph('2. Geologia regional', h1),
        Paragraph('Os comprimentos de correlação, as larguras de canais, as dimensões de lobos e os comprimentos de onda estruturais são especificados em metros. As grades regionais em resolução completa cobrem 3 x 3 km em Búzios e 5 x 5 km no SEAL, com feições geológicas definidas de forma consistente em coordenadas físicas.', body),
        scaled(surf,16.2,7.0),
        Paragraph('Figura 2. Superfícies de topo dos domínios regionais em resolução completa.', cap),
        table([
            ['Cenário','Extensão','Grade lateral','dx=dy','dz','Domínio nativo das propriedades'],
            ['Búzios','3 x 3 km','151 x 151','20 m','0,30 m','Profundidade TVDSS'],
            ['SEAL','5 x 5 km','251 x 251','20 m','0,30 m','Profundidade TVDSS']],
            [2.2,2.6,2.7,2.1,1.8,4.2]),
        PageBreak()]

    story += [
        Paragraph('3. Inputs disponíveis aos usuários do benchmark', h1),
        Paragraph('O modelo expõe todas as grandezas necessárias para formular DEM e modelos alternativos de modelagem direta de física de rochas na mesma grade de 0,30 m.', body),
        table([
            ['Grupo','Volumes-chave','Papel no benchmark'],
            ['Sistema poroso','phi; 3 frações de poros; 3 volumes de aspect ratio; critical_phi','Inputs prontos para DEM'],
            ['Matriz','Kmatrix, Gmatrix, rho_matrix + frações minerais explícitas','Inputs de RPM'],
            ['Fluidos','Sw, So, Sg, Kfluid, rho_fluid','Inputs para substituição de fluidos'],
            ['Estado Búzios','diagenesis_index, cementation_index, frame_common_index, frame_bulk_index, frame_shear_index','Condicionamento do frame carbonático e da dispersão observada nos poços'],
            ['Estado SEAL','compaction_index, cement_fraction, stress_index','Condicionamento do frame siliciclástico'],
            ['Verdade (/truth)','Kdry, Gdry, Ksat, rho_sat, Vp, Vs, Ip, Is, Vp/Vs','Alvos apenas para avaliação']],
            [2.5,8.2,4.7]),
        Spacer(1,.3*cm),
        Paragraph('O modelo candidato não deve usar o grupo /truth durante a predição. Essa separação é explícita na estrutura de arquivos e no guia de inputs de RPM.', body),
        PageBreak()]

    story += [
        Paragraph('4. Consistência física entre propriedades', h1),
        Paragraph('Os testes de validação rápida usam o mesmo motor causal dos modelos em resolução completa, mas com uma grade lateral reduzida. Os crossplots verificam explicitamente porosidade, Vp, Vs e densidade, tanto globalmente quanto dentro de cada fácies.', body),
        scaled(cross,16.4,10.5),
        Paragraph('Figura 3. Crossplots da validação rápida da v8. As cores indicam classes discretas de fácies; não constituem uma escala numérica de propriedade.', cap),
        PageBreak()]

    r = real_cal['real_wells']; m = real_cal['model_v8_full_resolution']
    story += [
        Paragraph('5. Calibração com poços reais de Búzios', h1),
        Paragraph('A dispersão do frame seco foi calibrada com 16.585 amostras simultâneas de DT, DTS e RHOB, após controle de qualidade, provenientes de 11 poços de Búzios. Os campos de variabilidade comum, volumétrica e cisalhante são espacialmente correlacionados; eles ampliam a dispersão sem romper Gassmann, o balanço de densidade ou as equações elásticas.', body),
        scaled(real_cross,16.6,9.3),
        Paragraph('Figura 4. Poços reais (linha superior) e v8 em resolução completa (linha inferior). Em cada painel, a cor representa a contagem de amostras por hexágono em escala logarítmica; não representa fácies nem valor de propriedade.', cap),
        table([
            ['Correlação de Pearson','Poços reais','v8 completo'],
            ['densidade-Vp',f"{r['corr_rho_vp']:.3f}",f"{m['corr_rho_vp']:.3f}"],
            ['densidade-Vs',f"{r['corr_rho_vs']:.3f}",f"{m['corr_rho_vs']:.3f}"],
            ['Vp-Vs',f"{r['corr_vp_vs']:.3f}",f"{m['corr_vp_vs']:.3f}"]],
            [7.0,4.2,4.2]),
        PageBreak()]

    story += [
        Paragraph('6. Produtos sísmicos', h1),
        Paragraph('A sísmica é gerada a partir de Vp, Vs e densidade por modelagem PP com Zoeppritz exato. Cinco partial stacks sobrepostos e um stack FULL modelado diretamente (0-40 graus) são gravados em TWT. Os stacks com ruído também são mapeados de volta para profundidade, permitindo comparação direta com pseudopoços e com a verdade de referência.', body),
        scaled(seis,16.4,7.2),
        Paragraph('Figura 5. Seções do stack FULL em grade reduzida da validação rápida, usando a convenção sísmica azul-branco-vermelho.', cap),
        Paragraph('FULL não é a média aritmética dos partial stacks; assim, as faixas angulares sobrepostas não são contabilizadas em duplicidade.', body),
        PageBreak()]

    story += [
        Paragraph('7. Validação automatizada', h1),
        table([
            ['Critério / métrica','Búzios - validação rápida','SEAL - validação rápida'],
            ['Status geral',bv['status'],sv['status']],
            ['Erro máximo de fechamento mineral',f"{bv['metrics']['mineral_closure_max_abs_error']:.2e}",f"{sv['metrics']['mineral_closure_max_abs_error']:.2e}"],
            ['Erro máximo de fechamento de fluidos',f"{bv['metrics']['fluid_closure_max_abs_error']:.2e}",f"{sv['metrics']['fluid_closure_max_abs_error']:.2e}"],
            ['Erro máximo de fechamento de poros',f"{bv['metrics']['pore_closure_max_abs_error']:.2e}",f"{sv['metrics']['pore_closure_max_abs_error']:.2e}"],
            ['Correlação global phi-Vp',f"{bv['metrics']['corr_phi_vp_global']:.3f}",f"{sv['metrics']['corr_phi_vp_global']:.3f}"],
            ['Correlação global phi-Vs',f"{bv['metrics']['corr_phi_vs_global']:.3f}",f"{sv['metrics']['corr_phi_vs_global']:.3f}"],
            ['Correlação global phi-rho',f"{bv['metrics']['corr_phi_rho_global']:.3f}",f"{sv['metrics']['corr_phi_rho_global']:.3f}"],
            ['Pior correlação intrafácies phi-Vs',f"{bv['metrics']['max_within_facies_corr_phi_vs']:.3f}",f"{sv['metrics']['max_within_facies_corr_phi_vs']:.3f}"],
            ['Separabilidade balanceada das fácies',f"{bv['metrics']['nearest_centroid_facies_balanced_accuracy']:.3f}",f"{sv['metrics']['nearest_centroid_facies_balanced_accuracy']:.3f}"],
            ['Específico do cenário',f"corr(dolomita,rho_matrix)={bv['metrics']['corr_dolomite_rho_matrix']:.3f}",f"corr(cimento,Kdry)={sv['metrics']['corr_cement_Kdry']:.3f}; corr(Sg,Kfluid)={sv['metrics']['corr_Sg_Kfluid']:.3f}"],
            ['Produtos sísmicos','PS01-PS05 + FULL','PS01-PS05 + FULL']],
            [6.0,4.7,4.7]),
        Spacer(1,.4*cm),
        Paragraph('A validação é condicional e algébrica: verifica fechamento mineral/fluidos/poros, balanço de massa, reconstrução elástica, ordenamento dos aspect ratios de poros e relações causais específicas de cada cenário.', body),
        PageBreak()]

    story += [
        Paragraph('8. Geração e armazenamento dos modelos em resolução completa', h1),
        Paragraph('O backend recomendado para resolução completa é a árvore organizada de diretórios NPY. Ela é intencionalmente transparente: cada input ou alvo 3D é armazenado como um volume NPY em um grupo nomeado. Isso evita a sobrecarga de escrita de um único arquivo muito grande observada com HDF5 nas grades regionais.', body),
        table([
            ['Comando','Finalidade'],
            ['python scripts/run_v8_npy.py --scenario all --profile full --stage all','Gera os dois modelos regionais completos'],
            ['python scripts/validate_v8_npy.py MODEL_ROOT --output validation_v8.json','Executa a validação física'],
            ['run_v8_full_models.sh','Geração + validação em um comando no Linux/macOS'],
            ['run_v8_full_models.bat','Geração + validação em um comando no Windows']],
            [9.4,6.0]),
        Spacer(1,.3*cm),
        Paragraph('Um backend HDF5 permanece disponível para testes de validação rápida em grade reduzida e demonstrações compactas. Os dois backends implementam o mesmo modelo causal.', body),
        PageBreak()]

    story += [
        Paragraph('9. Uso recomendado do benchmark', h1),
        Paragraph('Um primeiro experimento controlado deve fornecer os mesmos inputs causais da v8 a modelos DEM, soft-sand e constant-cement e, em seguida, comparar Kdry/Gdry e os Vp/Vs/rho saturados resultantes com /truth. Depois, podem ser impostos splits de treinamento baseados em poços e regiões espaciais ID/OOD sobre a mesma verdade regional.', body),
        Paragraph('A regra metodológica central é que a seleção de modelos e o ajuste de hiperparâmetros usem apenas a região/poços de treinamento; a verdade OOD permanece cega até a avaliação final.', body),
        Paragraph('A v8 foi, portanto, projetada para suportar tanto comparações de modelagem direta quanto experimentos posteriores de modelagem inversa sem alterar o estado geológico subjacente.', body),
        Spacer(1,.5*cm),
        Paragraph('Definições detalhadas das variáveis, limitações e instruções de reprodutibilidade estão disponíveis na documentação Markdown que acompanha o pacote.', sub)]

    doc.build(story)
    print(out)

if __name__ == '__main__':
    build()
