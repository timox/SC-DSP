declare name "Mix3 OrbitManual";
import("stdfaust.lib");

smooth = si.smooth(ba.tau2pole(0.012));
level(db) = ba.db2linear(db) : smooth;
bass = hslider("[0] Bass [unit:dB]",0,-60,6,0.1);
mid = hslider("[1] Mid [unit:dB]",0,-60,6,0.1);
treble = hslider("[2] Treble [unit:dB]",0,-60,6,0.1);
hp = hslider("[3] HP [unit:Hz][scale:log]",15,15,16000,1);
lp = hslider("[4] LP [unit:Hz][scale:log]",20000,30,20000,1);
trim = hslider("[5] Output [unit:dB]",0,-36,6,0.1);

// Extreme positions bypass each filter with a short crossfade.
freq(f) = min(0.45*ma.SR, max(15,exp(log(f):smooth)));
blend(w,x,y) = x + (w:smooth)*(y-x);
high(x) = blend(hp>15,x,fi.svf.hp(freq(hp),0.70710678,x));
low(x) = blend(lp<20000,x,fi.svf.lp(freq(lp),0.70710678,x));

// LR2 with inverted upper branch and phase matching on the bass.
lower(f) = fi.svf.lp(f,0.5);
upper(f) = fi.svf.hp(f,0.5) : *(-1);
split(a,b) = _ <: (lower(a) <: lower(b),upper(b) :> _),
                   (upper(a) <: lower(b),upper(b));
gain(d) = (ba.db2linear(d)*(d > -60)) : smooth;
eq = split(200,2000) : *(gain(bass)),*(gain(mid)),*(gain(treble)) :> _;

channel = eq : high : low : *(level(trim));
process = channel,channel;
