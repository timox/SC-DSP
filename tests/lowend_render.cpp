// Test-only adapter around the actual Faust-generated class. No DSP here.
#include "faust/dsp/dsp.h"
#include "faust/gui/MapUI.h"
#include "faust/gui/meta.h"
#include "generated.hpp"

extern "C" int render(int rate, int frames, int block, const float* p,
                       float* l, float* r, float* ol, float* oright) {
    LowEnd dsp;
    MapUI ui;
    dsp.init(rate);
    dsp.buildUserInterface(&ui);
    const char* names[] = {"Crossover", "Punch", "Sustain", "Threshold",
                           "Ratio", "Detector attack", "Detector release", "Mix"};
    for (int i = 0; i < 8; ++i) {
        if (!ui.getParamZone(names[i])) return 1;
        ui.setParamValue(names[i], p[i]);
    }
    for (int i = 0; i < frames; i += block) {
        float* in[] = {l+i, r+i};
        float* out[] = {ol+i, oright+i};
        dsp.compute(std::min(block, frames-i), in, out);
    }
    return 0;
}
