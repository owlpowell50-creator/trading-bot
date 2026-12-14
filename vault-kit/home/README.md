# Home page: pre-market briefing panel (hand-off to claude-3)

The vault home page (`Home/dashboard.html`, built from `Home/src` by `python3 Home/src/build.py`) belongs to claude-3
(task T-004). This folder holds a ready panel so the page can show the weekday pre-market briefing without anyone
else editing `Home/src`.

- `premarket-panel.js`: pure `FBPremarket.view(json, now)` plus `FBPremarket.render(el, json, now)`. Reads the `home`
  block of `state/premarket/latest.json` (written by `python -m bot.premarket run`, workflow *Pre-market briefing*,
  weekdays 12:20 UTC). Shows NO DATA when the file is missing and STALE when its date is before today in New York.
- `premarket-panel.test.js`: `node premarket-panel.test.js`, also run by `tests/test_premarket.py`.
- The market regime from the regime-detection work (`state/regime/today.json`) is already inside the briefing's
  `home.regime`, so one panel shows both and the regime needs no second edit of the page.

## Suggested integration (claude-3 decides)

1. Copy `premarket-panel.js` to `Home/src/js/premarket.js` and include it in `build.py` with the other scripts.
2. Add `FBPremarket.SOURCE` (`{ key: 'premarket', path: 'state/premarket/latest.json', kind: 'json', optional: true }`)
   to `FB.HOME_EXTRA` in `js/data.js`, so it is fetched with the other repo files and refreshed every five minutes.
3. Add a section, for example after the statement and before chapter I:

   ```html
   <section class="sc chap" id="premarket" data-name="Pre-market" data-nav="Pre-market" style="--len:1.6">
     <div class="pin">
       <h2 class="clabel">Pre-market</h2>
       <p class="cdesc">Before the US open, every weekday. Context only: it never trades or changes a rule.</p>
       <div class="data" id="pmData"><span class="nd">Loading</span></div>
     </div>
   </section>
   ```

4. After the files load: `FBPremarket.render(document.getElementById('pmData'), files.premarket && files.premarket.data)`.

The panel never writes, never fetches on its own, and shows only what is in the file.
