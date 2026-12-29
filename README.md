# Halo

A watch face for the Amazfit Balance 2 XT. I wanted the weather, sleep score, heart rate, BioCharge and battery on one screen without it looking like a dashboard.

<img src="preview.png" width="300" alt="Halo in its daytime colour">

Steps fill the ring around the edge. The dial changes colour between morning, day, dusk and night using the local sunrise and sunset. Always-on is black, with only the time, date, temperature and steps.

This is the first build and it still needs time on a real watch. Zepp doesn't list BioCharge for the XT, so that gauge may just show a dash.

## Building

Needs Node 22 and Python with numpy, scipy, pillow and matplotlib.

    npm install
    npm run build

That leaves `dist/halo.zpk`. Zepp's converter muddies the small icons, so `tools/package.py` puts the original colours back afterwards.

`npm run art` redraws the pictures. `npm run shots` runs the face with made up data and saves `shots.png`.
