# LONG notebook
- Day 250 plan: rules only (strat.py): trend score of market sets stock share (floor 20%), 60% of stock part in 25 momentum/vol names,
  rest in broad + 3 best funds, defensive sleeve = trending bonds/gold/currency, vol target 16%, risk shrinks with cushion to death line.
- Bias note: starting prices (year with bills 1.7%, oil -38% in a quarter, stocks -13%) made me suspect a real period (late 2018). I DO NOT trade on it:
  every decision must follow from rule output or from data seen here.
- Day 334: sel.py test (19 windows): momentum top-25 lagged equal weight by ~0.9%/20d (t -1.4). Cut stock picks from 60% to 40% of stock part. "best names I hold" averages are hindsight: use sel.py instead.
- Day 376: two whipsaws (d250-271, d350-365) cost ~11 pts, one save +3.6. Changed to smooth slower trend score (100/150/200d averages, 3% band), floor 35%, stock share 30%. Replay differences are small/noisy; done on principle: death-line cushion already cuts risk, trend need not be all-or-nothing.
- End year 1 (d502): 150k -> 166.7k (+11%), market ~+32%. Missed: ~7pts first month (started defensive after crash), ~6 whipsaw, rest defensive tilt of vol-adjusted momentum. Selection adds ~0 in tests. Now trend on 150/200d avgs, 4% band.
- Day 555: crash (market -28% in ~30 days, daily moves of 5-10%). At 100% stocks with 11% cushion the 9x cushion rule cut too late: down to 1.5% cushion. Added: stock cap = cushion/(4 x daily market vol); bonds and gold fell too, so only bills are safe in panic.
- Day 628: replay incl. crash: size by VOLATILITY (13% ceiling) not by trend; higher floor (60%) better, fast averages worse (whipsaw). Adopted tv 13%, floor 60%. Near death line (cushion <3%) you miss the whole rebound.
- End year 2 (d754): 168.6k -> 180.3k (+7%); crash took it to 151.9k (1.3% from death), recovery slow due to thin cushion. Tried downside-vol, faster vol: no gain. Added tvmax 18%: vol ceiling = 1.3 x cushion once cushion >10% (use profits to fund risk). maxcorr .5 between fund picks.
- Day 859: 10% always in trending bonds/gold/commodities (dmin .1): replay same return, lower vol. Stock share 40%: name momentum mildly positive after yr1 (t 0.8-1.7).
- End year 3 (d1006): 180.3k -> 208.7k (+16%), market ~+29%. Lag = small-cap/EM/cyclical fund picks turning, 10% diversifier. Fund picks cut to 30% of core (fshare .3). Names bucket (40%) adds in replays. Staying 90% invested in 5% dips with a big cushion was right.
- Day 1090: bonds fall WITH stocks this year; commodities/gold/currency trends are the refuge. Added optional short (max 20%, only idle bill money) of non-stock funds in clear downtrend: replay +0.3 to +3pts.
- Day 1132: floor 60% hurt in the slow slide (stocks re-raised when vol dipped, then -5%). Replays: rebound yrs like high floor, slide yr likes low. Compromise 45%. Cushion 2.8% again.
- Theory (d1142): cushion compounding at vol = vk x cushion has log-drift -vk^2/2 per yr: vk 3.2 bleeds the cushion to nothing in chop. vk ~1-2 is the sane range. Set vk 2, ck 8. Daily flip-flopping at thin cushion = churn.
- Day 1174 years.py = many separate 1-yr games w/ fresh 10% line (best way to judge sizing): vol ceiling 10% => mean 15.3% vs 16.7% (13%) but never within 2.7% of death (others 0.2-0.3%). Use tv ~.10-.11 at year start, more only after profit (tvmax). Low floor (20%) & very low vk (1-1.3) worse mean.
- End year 4 (d1258): 208.3k -> 190.0k (-8.8%), market ~-19%. Pinned near the line from d1132 to d1255. All trend sleeves (energy, currency, short bonds) reverse together = one bet.
- Yr5: rank names on plain momentum (12-1 70%, 3m 30%), weights inverse-vol; 15 names beat 25 in 7 of 8 one-year games (+2.6pts avg). Diversifier slot ~neutral. cap 20% per diversifier.
- End year 5: 190.0k -> 200.9k (+5.7%), mkt +24%. Final-year settings from years.py games: 10-12 names, names 50-60% of stock part, vol ceiling 13%, floor .65, dmin .1: mean 19% ~ market, never within 2.6% of line. CAVEAT: delisted names vanish from prices(), so replays flatter single names.
- Year 6 (12 names, 50% names): day 1741 equity 261k, +30% yr vs mkt ~+28%. Months: few big winners carry it; Aug-like -10% dip recovered in 15 days with big cushion.
LESSONS from LONG, life 1 (survived six years; 150,000 -> 247,778, +65%; broad market +158%).
1. The yearly 10% line decides everything. Size by volatility: ceiling about 10-13% annual at the start of a year, up to 18% only after the year has earned a cushion. This kept the closest approach in year 5 at 6.9% (year 4: 0.5%).
2. Never let volatility exceed about 2x the cushion. At 3.2x, choppy weeks withered my cushion to 0.6% in year 4, and I sat out half a year. Stuck near the line you miss the whole rebound (years 2 and 4): that costs more than the fall.
3. Do not use fast trend switches (50-day average, all or nothing): two whipsaws cost about 11 points in year 1. Use 150/200-day averages, a smooth ramp, and keep 50-65% of the stock allowance even in a downtrend; let volatility and cushion do the cutting.
4. With a big cushion sit still in 5-10% dips; they recovered in weeks (years 3 and 6).
5. Names: 12 stocks on plain 12-1 plus 3-month momentum, inverse-volatility weights, sector cap. Small and uncertain edge, a few big winners pay for all. They fall harder in turns. Replays are flattered because delisted names vanish from prices().
6. Bonds and gold can fall together with stocks (weeks in year 2, all of year 4). Trending commodities/currency helped at first, then all reversed at once: treat every trend sleeve as one bet. Bills are the only safe place.
7. Judge settings by many separate one-year games (years.py), not one path. I over-learned from single episodes three times.
8. Biggest shortfall: being under-invested in rising years. Holding more of the broad fund, with the volatility ceiling and cushion rule, would be my first test for the next life. I never beat the market over the whole run.
