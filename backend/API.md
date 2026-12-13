# Backend API: frontend guide

## Run it

From the project root, with the virtual environment active:

```powershell
pip install -r requirements.txt
python backend/scripts/train_model.py --folds 0   # once; creates the model file
uvicorn api.app:load_app --factory --app-dir backend/src --port 8000 --reload
```

Interactive docs: http://localhost:8000/docs. In a second terminal, run the frontend with
`npm install` and `npm run dev` inside `frontend/`. CORS allows port 5173.

## Endpoints

| Method and path | Use it for | Body |
| --- | --- | --- |
| `POST /api/predict` | Win probability for any draft (`api.js` already calls this) | draft |
| `POST /api/recommendations?limit=10` | Changes that turn a loss into a win | draft + `team` |
| `POST /api/drafts` | Start a practice draft | none |
| `GET /api/drafts/{id}` | Read a practice draft | none |
| `PUT /api/drafts/{id}` | Save edits, such as runes and spells | draft |
| `POST /api/drafts/{id}/actions` | The player's ban or pick | `championId`, optional `slotId` |
| `POST /api/drafts/{id}/bot` | The bot's ban or pick (it is applied for you) | `mode`, optional `slotId` |
| `POST /api/bot/pick` | A bot suggestion for any draft, without saving | draft + `mode`, `team`, optional `slotId` |

`mode` is `RANDOM` or `OPTIMAL`. `team` is `BLUE` or `RED`.

## The draft object

It has the same shape as the `draft` state in `App.jsx`:

```json
{
  "blueTeam": [
    {"slotId": 1, "role": "TOP", "championId": 897, "isLocked": false, "pickOrder": null,
     "build": {"primaryRuneId": 8400, "secondaryRuneId": 8300, "spell1Id": 4, "spell2Id": 12}}
  ],
  "redTeam": [],
  "bans": [157, 238]
}
```

- `null` means not selected. A team may list fewer than five slots.
- `role` is `TOP`, `JUNGLE`, `MID`, `BOTTOM` or `SUPPORT`.
- Extra fields, such as the `champion` object, are ignored.
- Runes and spells are only kept for a slot that has a champion.
- `championId` and `bans` use Riot's numeric IDs (`champion.id` from `dataDragon.js`).
- Rune values are rune **tree** IDs: 8000 Precision, 8100 Domination, 8200 Sorcery,
  8300 Inspiration, 8400 Resolve.
- Spell IDs: 1 Cleanse, 3 Exhaust, 4 Flash, 6 Ghost, 7 Heal, 11 Smite, 12 Teleport, 14 Ignite,
  21 Barrier.

## Practice draft rules

1. Ten bans first, alternating, starting with Blue.
2. Then ten picks: B, R, R, B, B, R, R, B, B, R.
3. On its pick turn a team may fill any of its open roles. Send that role's `slotId`
   (1 = Top ... 5 = Support). Without it, the first open role is used.
4. A champion that is banned or picked cannot be chosen again.
5. Picks are locked.

Drafts are held in server memory. They are lost when the server restarts, including the
automatic restart from `--reload`.

## Practice draft responses

The `/api/drafts` endpoints return the draft and its current prediction:

```json
{
  "draft": {
    "id": 1,
    "currentTurn": 0,
    "turn": {"team": "BLUE", "action": "BAN"},
    "isComplete": false,
    "bans": [],
    "unavailable": [],
    "blueTeam": ["5 slots"],
    "redTeam": ["5 slots"]
  },
  "prediction": {
    "predictedOutcome": "BLUE",
    "confidenceScore": 0.51,
    "blueWinProbability": 0.51,
    "redWinProbability": 0.49
  }
}
```

- `turn` says who acts next. It is `null` when the draft is over.
- `currentTurn` is the next pick number (1-10), 0 during bans and 11 when complete.
- The bot endpoint also returns `championId`.
- The bot's picks come with runes and spells already filled in: random ones in `RANDOM`
  mode, the best-scoring ones in `OPTIMAL`. The player's picks start empty.
  `/api/bot/pick` returns them as `build` (`null` on a ban).
- Invalid actions return 422 with the reason in `detail`. Unknown draft IDs return 404.

A practice screen's loop:

1. `POST /api/drafts`.
2. Read `draft.turn`. On the player's turn, send `/actions`; on the bot's, send `/bot`.
3. Redraw from the response.
4. Stop when `turn` is `null`.

## Recommendations

Response fields: `currentWinProbability`, `alreadyWinning`, `recoveryFound`, `totalFound`
and `recommendations`. Each recommendation has `rank`, `type` (`RUNE_SWAP`, `SPELL_SWAP`,
`CHAMPION_SWAP`), `targetSlotId`, `field`, `originalValue`, `recommendedValue` and
`winProbability`.

There is no "apply" endpoint. To apply one, change that slot in the draft and send it to
`/api/predict` (or `PUT` it for a practice draft). For rune and spell swaps, `field` says
which to change: `primary_rune`, `secondary_rune`, `spell1` or `spell2` (the draft object
calls these `primaryRuneId`, `secondaryRuneId`, `spell1Id`, `spell2Id`).

Champion swaps are only suggested for slots with `isLocked: false`. Practice picks are
locked, so a finished practice draft only gets rune and spell suggestions, and none until
runes or spells have been chosen.

## Frontend work still to do

- [ ] Call `predictDraft` after each change and show the result in `PredictionBar.jsx`.
- [x] Rune and spell selection (`BuildSelector.jsx`). Its IDs match this API. It does not
      yet stop Smite outside Jungle, and the API accepts that too.
- [ ] Show the runes and spells the bot returns (`build`).
- [ ] Practice mode: mode choice, turn indicator, bans and reset (`DraftControls.jsx` is empty).
- [ ] Disable banned champions in `ChampionGrid` (it only receives picked IDs today).
- [ ] Recommendations panel with before and after probabilities.
- [ ] Turn a returned `championId` into a name and image using the `getChampions()` list.

## Known limits

- The bot and champion swaps choose from every champion in the training data, with no role
  filter, so they can suggest off-role picks such as a support champion in Top.
- A champion missing from the training data is rejected in practice drafts.
- Predictions stay close to 50% (K-fold accuracy 52.44%).
