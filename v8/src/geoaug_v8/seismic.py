from __future__ import annotations

from dataclasses import dataclass

import numpy as np

try:
    import h5py
except ImportError:  # Only required by the optional HDF5 backend.
    h5py = None
from scipy.ndimage import gaussian_filter1d
from scipy.signal import fftconvolve
from scipy.signal.windows import tukey


@dataclass(frozen=True)
class StackBand:
    name: str
    angle_min_deg: float
    angle_max_deg: float
    frequency_hz: float


def interpolate_frequency_schedule(source_angles, source_frequencies, targets):
    slope, intercept = np.polyfit(np.asarray(source_angles,float),np.asarray(source_frequencies,float),deg=1)
    return intercept+slope*np.asarray(targets,float)


def bands_from_config(seismic_cfg):
    partial = seismic_cfg["partial_bands_deg"]
    centers=[0.5*(a+b) for a,b in partial]
    freqs=interpolate_frequency_schedule(seismic_cfg["source_angles_deg"],seismic_cfg["source_frequencies_hz"],centers)
    bands=[StackBand(f"PS{i:02d}",float(a),float(b),float(f)) for i,((a,b),f) in enumerate(zip(partial,freqs),start=1)]
    a,b=seismic_cfg["full_band_deg"]
    cf=0.5*(a+b)
    ff=float(interpolate_frequency_schedule(seismic_cfg["source_angles_deg"],seismic_cfg["source_frequencies_hz"],[cf])[0])
    bands.append(StackBand("FULL",float(a),float(b),ff))
    return tuple(bands)


def _ricker(frequency_hz,dt_s,duration_s=0.128):
    half=duration_s/2
    t=np.arange(-half,half+0.5*dt_s,dt_s)
    a=(np.pi*frequency_hz*t)**2
    w=(1.0-2.0*a)*np.exp(-a)
    return w.astype(float)


def phase_rotated_ricker_pair(frequency_hz,dt_s,phase_deg,duration_s=0.128):
    base=_ricker(frequency_hz,dt_s,duration_s)
    spectrum=np.fft.fft(base)
    quadrature=np.fft.ifft(-1j*np.sign(np.fft.fftfreq(len(base)))*spectrum).real
    phase=np.deg2rad(float(phase_deg))
    wavelet=np.cos(phase)*base+np.sin(phase)*quadrature
    qrot=np.cos(phase)*quadrature-np.sin(phase)*base
    return wavelet.astype(float),qrot.astype(float)


def _rpp_fast(vp1,vs1,rho1,vp2,vs2,rho2,angle_deg):
    theta1=np.complex64(np.deg2rad(float(angle_deg)))
    p=np.sin(theta1)/vp1
    theta2=np.arcsin(p*vp2); phi1=np.arcsin(p*vs1); phi2=np.arcsin(p*vs2)
    s1,s2=np.sin(phi1),np.sin(phi2)
    a=rho2*(1-2*s2**2)-rho1*(1-2*s1**2)
    b=rho2*(1-2*s2**2)+2*rho1*s1**2
    c=rho1*(1-2*s1**2)+2*rho2*s2**2
    d=2*(rho2*vs2**2-rho1*vs1**2)
    e=b*np.cos(theta1)/vp1+c*np.cos(theta2)/vp2
    f=b*np.cos(phi1)/vs1+c*np.cos(phi2)/vs2
    g=a-d*np.cos(theta1)/vp1*np.cos(phi2)/vs2
    h=a-d*np.cos(theta2)/vp2*np.cos(phi1)/vs1
    den=e*f+g*h*p**2
    num=f*(b*np.cos(theta1)/vp1-c*np.cos(theta2)/vp2)-h*p**2*(a+d*np.cos(theta1)/vp1*np.cos(phi2)/vs2)
    safe=np.where(np.abs(den)>1e-20,den,np.nan+0j)
    return (num/safe).astype(np.complex64,copy=False)


def build_weight_matrix(bands,angle_increment_deg=0.5,tukey_alpha=0.4):
    lo=min(b.angle_min_deg for b in bands); hi=max(b.angle_max_deg for b in bands)
    n=int(round((hi-lo)/angle_increment_deg))+1
    angles=lo+angle_increment_deg*np.arange(n)
    weights=np.zeros((len(bands),n),dtype=np.float64)
    for i,b in enumerate(bands):
        idx=np.flatnonzero((angles>=b.angle_min_deg-1e-10)&(angles<=b.angle_max_deg+1e-10))
        w=tukey(len(idx),alpha=tukey_alpha,sym=True)
        if not np.any(w): w=np.ones(len(idx))
        weights[i,idx]=w/w.sum()
    return angles,weights


def _convolve_complex(reflectivity,wavelet,quadrature):
    shape=(1,)*(reflectivity.ndim-1)+(len(wavelet),)
    return fftconvolve(reflectivity.real,wavelet.reshape(shape),mode="same",axes=-1)-fftconvolve(reflectivity.imag,quadrature.reshape(shape),mode="same",axes=-1)


def forward_stacks_block(vp,vs,rho,bands,*,dt_s,phase_rotation_deg,angle_increment_deg,tukey_alpha,noise_fraction,rng,wavelet_duration_s):
    vp=np.asarray(vp,dtype=np.float32); vs=np.asarray(vs,dtype=np.float32); rho=np.asarray(rho,dtype=np.float32)
    if any((not np.all(np.isfinite(a))) or np.any(a<=0) for a in (vp,vs,rho)): raise ValueError("elastic block must be finite and positive")
    angles,weights=build_weight_matrix(bands,angle_increment_deg,tukey_alpha)
    vp1,vp2=vp[...,:-1].astype(np.complex64),vp[...,1:].astype(np.complex64)
    vs1,vs2=vs[...,:-1].astype(np.complex64),vs[...,1:].astype(np.complex64)
    r1,r2=rho[...,:-1].astype(np.complex64),rho[...,1:].astype(np.complex64)
    averaged=[np.zeros(vp.shape[:-1]+(vp.shape[-1]-1,),dtype=np.complex64) for _ in bands]
    crit_num=np.zeros(len(bands)); crit_den=np.zeros(len(bands)); max_imag=np.zeros(len(bands))
    for j,angle in enumerate(angles):
        active=np.flatnonzero(weights[:,j]>0)
        if active.size==0: continue
        rpp=_rpp_fast(vp1,vs1,r1,vp2,vs2,r2,angle)
        critical=(np.sin(np.deg2rad(angle))/vp[...,:-1])*vp[...,1:]>1
        count,total=float(critical.sum()),float(critical.size)
        for k in active:
            w=float(weights[k,j]); averaged[k]+=np.float32(w)*rpp; crit_num[k]+=w*count; crit_den[k]+=w*total; max_imag[k]=max(max_imag[k],float(np.nanmax(np.abs(rpp.imag))))
    clean=[]; wavelets=[]; quadratures=[]
    for k,b in enumerate(bands):
        refl=np.zeros(vp.shape,dtype=np.complex64); refl[...,1:]=averaged[k]
        w,q=phase_rotated_ricker_pair(b.frequency_hz,dt_s,phase_rotation_deg,wavelet_duration_s)
        clean.append(_convolve_complex(refl,w,q).astype(np.float32)); wavelets.append(w); quadratures.append(q)
    clean=np.stack(clean,axis=-1)
    if noise_fraction>0:
        noise=rng.normal(size=clean.shape)
        noise=gaussian_filter1d(noise,sigma=1.2,axis=-2,mode="reflect")
        noise-=noise.mean(axis=-2,keepdims=True); noise/=noise.std(axis=-2,keepdims=True)+1e-12
        signal_rms=np.sqrt(np.mean(clean.astype(float)**2,axis=-2,keepdims=True)); scaled=noise_fraction*signal_rms*noise
        noisy=(clean+scaled).astype(np.float32)
    else:
        noisy=clean.copy(); scaled=np.zeros_like(clean)
    diag={
        "angles":angles,"weights":weights,"effective_centers":weights@angles,
        "postcritical_fraction":crit_num/np.maximum(crit_den,1),"max_imag":max_imag,
        "wavelets":np.stack(wavelets),"quadrature_wavelets":np.stack(quadratures),
        "noise_ratio_median":np.median((np.sqrt(np.mean(scaled.astype(float)**2,axis=-2))/np.maximum(np.sqrt(np.mean(clean.astype(float)**2,axis=-2)),1e-12)).reshape(-1,len(bands)),axis=0),
    }
    return noisy,clean,diag


def absolute_top_twt(top_depth, overburden):
    water_depth=float(overburden["water_depth_m"]); water_vp=float(overburden["water_vp_m_s"]); v0=float(overburden["sediment_vp_top_m_s"]); grad=float(overburden["sediment_velocity_gradient_s_inv"])
    sediment=np.maximum(top_depth-water_depth,0)
    water_twt=2*water_depth/water_vp
    sed_twt=(2/grad)*np.log1p(grad*sediment/v0) if grad>0 else 2*sediment/v0
    return water_twt+sed_twt


def create_twt_mapping(h5_path,config,*,xy_block=16):
    if h5py is None:
        raise RuntimeError("The HDF5 seismic backend requires h5py; use the NPY backend otherwise.")
    with h5py.File(h5_path,"r+") as h5:
        x=h5["coordinates/x_m"][:]; y=h5["coordinates/y_m"][:]; z=h5["coordinates/z_tvdss_m"][:]
        nx,ny,nz=len(x),len(y),len(z); dz=float(config.grid["dz_m"])
        mapping=h5.require_group("mapping")
        if "twt_s" in mapping: del mapping["twt_s"]
        ds=mapping.create_dataset("twt_s",shape=(nx,ny,nz),dtype=np.float32,chunks=(min(xy_block,nx),min(xy_block,ny),nz),fillvalue=np.nan)
        ds.attrs["units"]="s"; ds.attrs["role"]="coordinate"; ds.attrs["description"]="Trace-specific absolute two-way time at each depth sample."
        top=h5["geology/top_depth_m"][:]; top_twt=absolute_top_twt(top,config.overburden).astype(np.float32)
        mapping.create_dataset("top_twt_s",data=top_twt)
        base_twt=np.full((nx,ny),np.nan,dtype=np.float32)
        for ix0 in range(0,nx,xy_block):
            ix1=min(ix0+xy_block,nx)
            for iy0 in range(0,ny,xy_block):
                iy1=min(iy0+xy_block,ny)
                vp=h5["truth/Vp"][ix0:ix1,iy0:iy1,:]
                mask=h5["geology/reservoir_mask"][ix0:ix1,iy0:iy1,:].astype(bool)
                out=np.full(vp.shape,np.nan,dtype=np.float32)
                for i in range(vp.shape[0]):
                    for j in range(vp.shape[1]):
                        idx=np.flatnonzero(mask[i,j])
                        if idx.size<2: continue
                        i0,i1=idx[0],idx[-1]
                        v=vp[i,j,i0:i1+1].astype(float)
                        t=np.empty(len(v),dtype=float); t[0]=float(top_twt[ix0+i,iy0+j])
                        if len(v)>1:
                            inc=dz*(1.0/v[:-1]+1.0/v[1:])
                            t[1:]=t[0]+np.cumsum(inc)
                        out[i,j,i0:i1+1]=t.astype(np.float32); base_twt[ix0+i,iy0+j]=t[-1]
                ds[ix0:ix1,iy0:iy1,:]=out
        mapping.create_dataset("base_twt_s",data=base_twt)
        return float(np.nanmin(top_twt)),float(np.nanmax(base_twt))


def generate_seismic(h5_path,config,*,xy_block=16):
    if h5py is None:
        raise RuntimeError("The HDF5 seismic backend requires h5py; use the NPY backend otherwise.")
    tmin,tmax=create_twt_mapping(h5_path,config,xy_block=xy_block)
    sc=config.seismic; dt=float(sc["dt_s"])
    start=np.floor(tmin/dt)*dt; stop=np.ceil(tmax/dt)*dt; nt=int(round((stop-start)/dt))+1; time=start+dt*np.arange(nt,dtype=np.float64)
    bands=bands_from_config(sc)
    with h5py.File(h5_path,"r+") as h5:
        x=h5["coordinates/x_m"][:]; y=h5["coordinates/y_m"][:]; z=h5["coordinates/z_tvdss_m"][:]; nx,ny,nz=len(x),len(y),len(z)
        seis=h5.require_group("seismic"); timeg=seis.require_group("time"); depthg=seis.require_group("depth_aligned")
        if "twt_s" in timeg: del timeg["twt_s"]
        timeg.create_dataset("twt_s",data=time); timeg["twt_s"].attrs["units"]="s"
        for b in bands:
            for suffix in ("","_clean"):
                name=b.name+suffix
                if name in timeg: del timeg[name]
                d=timeg.create_dataset(name,shape=(nx,ny,nt),dtype=np.float32,chunks=(min(xy_block,nx),min(xy_block,ny),nt))
                d.attrs["units"]="relative amplitude"; d.attrs["angle_min_deg"]=b.angle_min_deg; d.attrs["angle_max_deg"]=b.angle_max_deg; d.attrs["frequency_hz"]=b.frequency_hz
            if b.name in depthg: del depthg[b.name]
            d=depthg.create_dataset(b.name,shape=(nx,ny,nz),dtype=np.float32,chunks=(min(xy_block,nx),min(xy_block,ny),min(96,nz)),fillvalue=np.nan); d.attrs["units"]="relative amplitude"; d.attrs["native_domain"]="TWT"
        all_diag=[]
        block_index=0
        for ix0 in range(0,nx,xy_block):
            ix1=min(ix0+xy_block,nx)
            for iy0 in range(0,ny,xy_block):
                iy1=min(iy0+xy_block,ny)
                twtd=h5["mapping/twt_s"][ix0:ix1,iy0:iy1,:]
                mask=h5["geology/reservoir_mask"][ix0:ix1,iy0:iy1,:].astype(bool)
                elastic=[]
                for path in ("truth/Vp","truth/Vs","truth/rho_sat"):
                    src=h5[path][ix0:ix1,iy0:iy1,:]
                    out=np.empty((ix1-ix0,iy1-iy0,nt),dtype=np.float32)
                    for i in range(out.shape[0]):
                        for j in range(out.shape[1]):
                            idx=np.flatnonzero(mask[i,j] & np.isfinite(twtd[i,j]))
                            vals=src[i,j,idx]; tt=twtd[i,j,idx]
                            out[i,j]=np.interp(time,tt,vals,left=vals[0],right=vals[-1]).astype(np.float32)
                    elastic.append(out)
                rng=np.random.default_rng(config.seed+900000+block_index)
                noisy,clean,diag=forward_stacks_block(*elastic,bands,dt_s=dt,phase_rotation_deg=float(sc["phase_rotation_deg"]),angle_increment_deg=float(sc["angle_increment_deg"]),tukey_alpha=float(sc["tukey_alpha"]),noise_fraction=float(sc["noise_fraction"]),rng=rng,wavelet_duration_s=float(sc["wavelet_duration_s"]))
                for k,b in enumerate(bands):
                    timeg[b.name][ix0:ix1,iy0:iy1,:]=noisy[...,k]; timeg[b.name+"_clean"][ix0:ix1,iy0:iy1,:]=clean[...,k]
                    aligned=np.full((ix1-ix0,iy1-iy0,nz),np.nan,dtype=np.float32)
                    for i in range(aligned.shape[0]):
                        for j in range(aligned.shape[1]):
                            valid=mask[i,j] & np.isfinite(twtd[i,j])
                            aligned[i,j,valid]=np.interp(twtd[i,j,valid],time,noisy[i,j,:,k]).astype(np.float32)
                    depthg[b.name][ix0:ix1,iy0:iy1,:]=aligned
                all_diag.append(diag); block_index+=1
        meta=seis.require_group("metadata")
        meta.attrs["bands_json"]=str([{"name":b.name,"min":b.angle_min_deg,"max":b.angle_max_deg,"frequency_hz":b.frequency_hz} for b in bands])
        meta.attrs["color_convention"]="seismic blue-white-red, symmetric about zero"
        meta.attrs["full_stack_note"]="FULL is forward modelled directly over 0-40 degrees; it is not the arithmetic mean of partial stacks."
        if all_diag:
            eff=np.asarray(all_diag[0]["effective_centers"]); meta.attrs["effective_centers_deg"]=eff
    return h5_path
