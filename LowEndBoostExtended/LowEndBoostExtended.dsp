declare name "LowEnd Boost Extended";
declare description "Stereo bass bell with explicit gain, no automatic protection";
import("stdfaust.lib");

freq = hslider("Frequency[unit:Hz][scale:log]",80,20,500,1) : si.smoo : max(20);
boost = hslider("Boost[unit:dB]",6,0,36,0.1) : si.smoo;
q = hslider("Focus",1.4,0.5,4,0.1) : si.smoo : max(0.5);

process = par(i,2,fi.svf.bell(freq,q,boost));
