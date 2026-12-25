# Low Tide

An open-world browser game built on three.js. Dex Marrin comes home to Port Calder to find out what happened to his brother.

## Run it

```
npm install
npm run dev        # http://localhost:5173
npm run build      # static site in dist/
```

It needs WebGL 2. Quality is guessed from the graphics card on first run; change it under Settings.

## Controls

| | |
|---|---|
| Move or steer | W A S D |
| Look, attack, aim | Mouse, left button, right button |
| Sprint, jump or handbrake, crouch | Shift, Space, C |
| Enter or leave a vehicle | F |
| Use, talk, shop, start a mission | E |
| Reload, choose weapon | R, 1 to 6 or wheel |
| Nitrous in a tuned car | Shift |
| Photo mode | O |
| Horn, radio, look behind | H, Q, B |
| Map, pause | M, P |

Gamepads and touch screens work too.

## What is in it

- A street grid with a downtown, brick quarter, seafront, park, port and pier, with traffic lights the traffic obeys
- Ten story missions, plus courier runs, taxi shifts and three street races, two of them against rival drivers
- Ten vehicles to steal, nine of them for sale, with respray, repair and a chop shop
- Residents with homes, jobs and daily schedules; they flee, fight back or call the police
- Five wanted levels: patrol cars that shoot from two stars, ram from three and bring tactical units from four, with a search you can escape. From three stars expect roadblocks with spike strips and a helicopter with a searchlight, which can be shot down
- Grenades, muggers to chase down, six stunt ramps, 24 hidden bundles, 16 achievements and a photo mode
- Engine, tyre, plating and nitrous upgrades for cars you own, kept in the save
- Gun shops, food, clothes, a car dealer, respray shops, three businesses that earn money
- Day and night, rain and wet streets, reflections, dynamic shadows, three procedural radio stations
- Three save slots, autosave, and save codes to move a game to another device

## Tests

```
npm test                     # simulation: 55 tests, no browser needed
npm run build && npm run e2e # 13 browser tests with real input; needs Playwright
SHARD=0/2 npm run e2e        # half of them, to run two halves side by side
```

See [docs/DESIGN.md](docs/DESIGN.md) for how it is put together and `licenses/` for third-party assets.

## Credits

- Character models and motion capture: Microsoft Rocketbox Avatar Library, MIT
- Apex Concept: adapted from "Car Concept" by Eric Chadwick, Darmstadt Graphics Group, CC BY 4.0
- three.js and meshoptimizer, MIT. Barlow typeface, SIL OFL 1.1
- Everything else, including the city, the other nine vehicles, props, textures, story, sound and music, was made for this game
