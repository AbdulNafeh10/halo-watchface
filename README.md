# Halo

A watch face for the Amazfit Balance 2 XT. I wanted the weather, sleep score, heart rate, BioCharge and battery on one screen without it looking like a dashboard.

<img src="preview.png" width="300" alt="Halo in its daytime colour">

Steps fill the ring around the edge. The dial changes colour between morning, day, dusk and night using the local sunrise and sunset. Always-on is black, with only the time, date, temperature and steps.

It runs on my own watch. I haven't tried it on any other model.

## Building

Needs Node 22 and Python with numpy, scipy, pillow and matplotlib.

    npm install
    npm run build

That leaves `dist/halo.zpk`. Zepp's converter muddies the small icons, so `tools/package.py` puts the original colours back afterwards.

`npm run art` redraws the pictures. `npm run shots` runs the face with made up data and saves `shots.png`. `npm run soak` lives through a few hundred pretend days of sleeping, waking and failing sensors.
