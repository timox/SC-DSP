declare name "Low End";
declare description "Stereo-linked low-band envelope shaping with offline-calibrated profiles";
import("stdfaust.lib");

smooth = si.smoo;
cutoff = hslider("Crossover[unit:Hz][scale:log]",120,50,300,1) : smooth : max(50);
punch = hslider("Punch[unit:dB]",0,-6,9,0.1) : smooth;
sustain = hslider("Sustain[unit:dB]",0,-6,6,0.1) : smooth;
threshold = hslider("Threshold[unit:dB]",-24,-48,0,0.1) : smooth;
ratio = hslider("Ratio",1,1,6,0.1) : smooth : max(1);
attack = hslider("Detector attack[unit:ms]",45,15,100,1) : smooth : max(15);
release = hslider("Detector release[unit:ms]",120,50,300,1) : smooth : max(50);
mix = hslider("Mix[unit:%]",100,0,100,1) : *(0.01) : smooth;
meterDb(x) = 20 * log10(max(1e-6,x));
clamp(lo,hi,x) = max(lo,min(hi,x));

shape(l,r) = l*g,r*g with {
    peak = max(abs(l),abs(r));
    fast = peak : an.amp_follower_ar(0.002,0.035);
    slow = peak : an.amp_follower_ar(attack*0.001,release*0.001);
    onset = clamp(0,1,(meterDb(fast)-meterDb(slow))/12);
    // Suppress onset detection near silence.
    activity = clamp(0,1,(meterDb(fast)+75)/20);
    transient = onset*activity;
    reduction = min(12,max(0,meterDb(slow)-threshold)*(1-1/ratio));
    db = (punch*transient+sustain*(1-transient)-reduction) : si.smooth(ba.tau2pole(0.003));
    g = 1+mix*(ba.db2linear(db)-1);
};

process = fi.crossover2LR4(cutoff),fi.crossover2LR4(cutoff)
    : route(4,4,(1,1),(3,2),(2,3),(4,4))
    : shape,_,_
    : route(4,2,(1,1),(3,1),(2,2),(4,2));
