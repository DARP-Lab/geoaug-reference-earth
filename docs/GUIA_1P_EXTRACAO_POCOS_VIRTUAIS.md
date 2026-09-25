# Guia rápido — extração de poços virtuais no GeoAug Reference Earth

**DeepLab - Laboratório de Geofísica, Instituto de Geociências, Unicamp**

No GeoAug Reference Earth, um poço vertical é uma coluna `(x,y)` do modelo 3D. Todas as variáveis de profundidade compartilham a mesma grade (`dx=dy=20 m`, `dz=0,30 m`), portanto o perfil extraído é internamente consistente.

## 1. Gere os modelos estáticos em resolução completa

```bash
pip install -r requirements.txt
# Windows
run_full_models.bat
# Linux/macOS
./run_full_models.sh
```

Raízes esperadas:

- `outputs/full_resolution_models/buzios/Buzios_3x3km/`
- `outputs/full_resolution_models/seal/SEAL_5x5km/`

## 2. Extraia um poço completo

```bash
python scripts/extract_virtual_wells_npy.py \
  outputs/full_resolution_models/buzios/Buzios_3x3km \
  --x-m 1200 --y-m 1800 \
  --well-name BUZ_W01 \
  --output wells/BUZ_W01.csv
```

O script usa o nó de grade mais próximo da coordenada solicitada e, por padrão, exporta somente o intervalo entre topo e base do reservatório.

## 3. O que sai no CSV

Um único CSV reúne: **DEPTH + TWT**, fácies/zonas, mineralogia, `PHI`, frações e *aspect ratios* das famílias de poros, saturações, diagênese/cimento/compactação, `Kmatrix/Gmatrix/rho_matrix`, `Kfluid/rho_fluid`, **ground truth** (`Kdry`, `Gdry`, `Ksat`, `rho`, `Vp`, `Vs`, `Ip`, `Is`, `Vp/Vs`) e **PS01-PS05 + FULL depth-aligned**.

Também é criado `BUZ_W01_metadata.json` com coordenadas solicitada/real, índices da grade, topo/base, amostragem, unidades e papel de cada coluna.

Para exportar também os traços sísmicos no domínio nativo de tempo:

```bash
... --include-native-time-seismic
```

## 4. Extração em lote

Crie um CSV com `name,x_m,y_m` e rode:

```bash
python scripts/extract_virtual_wells_npy.py MODEL_ROOT \
  --locations-csv examples/virtual_well_locations.csv \
  --output-dir wells/
```

**Regra do benchmark:** variáveis `TRUE_*` são referências para validação. Não devem ser usadas como entradas do modelo em testes cegos/OOD. Use `--mode rpm` quando quiser somente os condicionantes e inputs DEM/RPM.
