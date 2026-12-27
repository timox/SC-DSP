// Test-only adapter around the actual Faust-generated class. No DSP here.
#include "faust/dsp/dsp.h"
#include "faust/gui/MapUI.h"
#include "faust/gui/meta.h"
#include "generated.hpp"

extern "C" int render(int rate, int frames, int block, const float* p,
                       float* l, float* r, float* ol, float* oright,
                       int change, const float* next) {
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
    for (int i = 0; i < frames;) {
        if (i == change)
            for (int k = 0; k < 8; ++k)
                ui.setParamValue(names[k], next[k]);
        int count = std::min(block, frames-i);
        if (i < change) count = std::min(count, change-i);
        float* in[] = {l+i, r+i};
        float* out[] = {ol+i, oright+i};
        dsp.compute(count, in, out);
        i += count;
    }
    return 0;
}
