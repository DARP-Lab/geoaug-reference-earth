#!/usr/bin/env python3
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'GUIA_1P_EXTRACAO_POCOS_VIRTUAIS.pdf'
DEEPLAB = Path('/mnt/data/user-XPfM65W4cQVHkWAmWXqJPPZi/305ed2dd3d5b42788567748bbca2fa50/mnt/data/avo_branding_work/logos/deeplab.png')
IG = Path('/mnt/data/logo_horizontal-portal.png')
UNICAMP = Path('/mnt/data/UNICAMP_logo.svg.png')

styles = getSampleStyleSheet()
TITLE = ParagraphStyle('title', parent=styles['Title'], fontName='Helvetica-Bold', fontSize=15.2, leading=17.5, textColor=colors.HexColor('#17324D'), spaceAfter=3)
SUB = ParagraphStyle('sub', parent=styles['Normal'], fontName='Helvetica', fontSize=7.8, leading=9.4, textColor=colors.HexColor('#465A6E'))
H = ParagraphStyle('h', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=9.2, leading=10.8, textColor=colors.HexColor('#17324D'), spaceBefore=2, spaceAfter=2)
B = ParagraphStyle('b', parent=styles['BodyText'], fontName='Helvetica', fontSize=7.8, leading=9.6, spaceAfter=2.2)
SMALL = ParagraphStyle('small', parent=B, fontSize=7.1, leading=8.6)
CODE = ParagraphStyle('code', parent=styles['Code'], fontName='Courier', fontSize=6.25, leading=7.6, textColor=colors.HexColor('#18222C'), backColor=colors.HexColor('#F1F4F7'), borderPadding=5, leftIndent=0, spaceBefore=6.5, spaceAfter=6.0)
NOTE = ParagraphStyle('note', parent=B, fontName='Helvetica-Bold', fontSize=7.3, leading=9.0, textColor=colors.HexColor('#7A331E'))


def logo(path, max_w, max_h=0.95*cm):
    if not path.exists():
        return Paragraph('', B)
    img = Image(str(path))
    img._restrictSize(max_w, max_h)
    return img


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.25*cm, rightMargin=1.25*cm, topMargin=0.9*cm, bottomMargin=0.8*cm, title='Guia rapido - extracao de pocos virtuais GeoAug v8', author='DeepLab - Instituto de Geociencias - Unicamp')
story=[]
header = Table([[logo(DEEPLAB,4.2*cm), logo(IG,4.8*cm), logo(UNICAMP,4.2*cm)]], colWidths=[5.7*cm,5.7*cm,5.7*cm])
header.setStyle(TableStyle([('ALIGN',(0,0),(-1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('BOTTOMPADDING',(0,0),(-1,-1),2)]))
story += [header, Paragraph('Guia rápido - extração de poços virtuais no GeoAug Benchmark v8', TITLE), Paragraph('<b>DeepLab - Laboratório de Geofísica, Instituto de Geociências, Unicamp</b>', SUB), Spacer(1,0.18*cm)]
intro = Table([[Paragraph('<b>Conceito:</b> um poço vertical é uma coluna (x,y) do modelo 3D. Todas as propriedades usam a mesma grade lateral e vertical, portanto mineralogia, porosidade, fluidos, inputs DEM/RPM, ground truth e sísmica depth-aligned permanecem coerentes amostra a amostra.', B)]], colWidths=[17.1*cm])
intro.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#EAF1F7')),('BOX',(0,0),(-1,-1),0.5,colors.HexColor('#8AA2B8')),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
story += [intro, Spacer(1,0.08*cm)]

# Two-column middle section
left=[]
left += [Paragraph('1. Gere os modelos estáticos em resolução completa', H), Paragraph('Na raiz do pacote v8:', B), Paragraph('pip install -r requirements.txt<br/>Windows: run_v8_full_models.bat<br/>Linux/macOS: ./run_v8_full_models.sh', CODE), Paragraph('<b>Raízes:</b><br/>Buzios: outputs/full_resolution_models/buzios/Buzios_3x3km_v8/<br/>SEAL: outputs/full_resolution_models/seal/SEAL_5x5km_v8/', SMALL)]
left += [Paragraph('2. Extraia um poço completo', H), Paragraph('python scripts/extract_virtual_wells_npy.py<br/>outputs/full_resolution_models/buzios/Buzios_3x3km_v8<br/>--x-m 1200 --y-m 1800<br/>--well-name BUZ_W01<br/>--output wells/BUZ_W01.csv', CODE), Paragraph('O nó de grade mais próximo é usado. Por padrão, somente o intervalo entre topo e base do reservatório é exportado.', SMALL)]

right=[]
right += [Paragraph('3. Conteúdo do CSV', H), Paragraph('<b>Coordenadas:</b> DEPTH_TVDSS_M, TWT_S<br/><b>Geologia:</b> FACIES, ZONE, DEPOSITIONAL_ELEMENT<br/><b>RPM/DEM:</b> PHI, familias de poros, aspect ratios, critical phi, mineralogia, fluidos, diagênese/cimento/compactação, Kmatrix, Gmatrix, rho_matrix, Kfluid, rho_fluid<br/><b>Ground truth:</b> TRUE_KDRY, TRUE_GDRY, TRUE_KSAT, TRUE_RHO_SAT, TRUE_VP, TRUE_VS, TRUE_IP, TRUE_IS, TRUE_VPVS<br/><b>Sismica:</b> SEIS_PS01 ... SEIS_PS05 + SEIS_FULL', SMALL), Paragraph('Também é criado <b>BUZ_W01_metadata.json</b> com coordenadas solicitada/real, índices, topo/base, dz, unidades e papel de cada coluna.', SMALL), Paragraph('Opcional - sísmica no TWT nativo:', H), Paragraph('... --include-native-time-seismic', CODE)]
right += [Paragraph('4. Muitos poços de uma vez', H), Paragraph('Use um CSV com colunas <b>name,x_m,y_m</b>:', SMALL), Paragraph('python scripts/extract_virtual_wells_npy.py MODEL_ROOT<br/>--locations-csv examples/virtual_well_locations.csv<br/>--output-dir wells/', CODE), Paragraph('Acrescente <font name="Courier">--mode rpm</font> para exportar somente condicionantes e inputs DEM/RPM.', SMALL)]

mid = Table([[left,right]], colWidths=[8.4*cm,8.4*cm], hAlign='CENTER')
mid.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('LINEAFTER',(0,0),(0,0),0.35,colors.HexColor('#C4CDD5'))]))
story += [mid, Spacer(1,0.05*cm)]

rule = Table([[Paragraph('<b>Regra do benchmark:</b> colunas TRUE_* são referência para validação e scoring. Não use ground truth como input em testes cegos/OOD. O arquivo de metadados identifica o papel e a unidade de cada variável.', NOTE)]], colWidths=[17.1*cm])
rule.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#FFF3E8')),('BOX',(0,0),(-1,-1),0.55,colors.HexColor('#D88A5A')),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
story += [rule, Spacer(1,0.06*cm), Paragraph('Script oficial: scripts/extract_virtual_wells_npy.py   |   Guia detalhado: docs/RPM_INPUTS.md   |   GeoAug Benchmark v8', SUB)]

doc.build(story)
print(OUT)
