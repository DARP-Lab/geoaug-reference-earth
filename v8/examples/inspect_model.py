from pathlib import Path
import h5py
MODEL=Path('outputs/quick_validation/buzios/Buzios_3x3km_quick_validation_v8.h5')
with h5py.File(MODEL,'r') as h5:
    def visit(name,obj):
        if isinstance(obj,h5py.Dataset): print(f'{name:55s} {obj.shape!s:20s} {obj.dtype}')
    h5.visititems(visit)
