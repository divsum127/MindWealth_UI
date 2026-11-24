# Frontend changes needed from Parth — macro_tasks rows 4.12 and 5c.2 (24 Oct 2026)

Frontend tree is `/home/ubuntu/MindwealthUI_Vue` (dev, branch `ui-dev`, :8514). It is outside the MindWealth_UI repo, so these were **not** edited by the backend session. Backend/API parts are already done on dev.

## 4.12 CAPE tile looks dimmed (EXTREME pulse fades to 15% opacity)

Verified: CAPE is not PENDING (`pending_variables = []`, EXTREME, 41.84x). EXTREME tiles use class `heat-ext`, which runs the shared `pu` keyframes (`opacity 1 → 0.15 → 1`, 2s), so a screenshot can catch the whole tile at 15% opacity.

Change in `assets/css/main.css` (line ~577, keyframes at ~126):

```css
/* replace on .heat-ext: animation:pu 2s infinite  →  animation:pu-glow 2s infinite */
.heat-ext{background:rgba(192,57,43,0.3);border:1px solid rgba(192,57,43,0.5);color:var(--red);animation:pu-glow 2s infinite}
@keyframes pu-glow{
  0%,100%{box-shadow:0 0 0 0 rgba(192,57,43,0);border-color:rgba(192,57,43,0.5)}
  50%{box-shadow:0 0 8px 2px rgba(192,57,43,0.55);border-color:rgba(192,57,43,0.95)}
}
```
Keep `pu` for the small live dots (`.ld`, `.rsd`). Result: tile text and fill stay at full opacity; only the border/glow pulses.

## 5c.2 Show the tier basis beside the tier

API (dev :8507, from the next nightly; the heatmap endpoint also fills it for older snapshots) now returns `tier_basis` on every `variables_dashboard` / `/macro/variables/heatmap` row, e.g.
`absolute gate (ratio): RARE ≥1.1 or ≤0.95, EXTREME ≥1.2 or ≤0.85; percentile is context only`.

Change: map `tier_basis` through the variables mapper and `types/api.ts` (next to `rare_gate`), then in `components/runic/RunicVariablesPanel.vue` "Today" cell:

```vue
<td>
  <span class="runic-tier" :class="row.tier_class">{{ row.tier }}</span>
  <br><span class="runic-body" style="font-size:9px">{{ row.tier_basis }}</span>
</td>
```
Also show it in the heatmap tile tooltip if there is one. The row already shows the percentile; the label stops the two reading as contradictory (VXTS RARE at 38th pctile, WTI RARE at 22nd).

## HY row (4.4) — optional
`current_display` is now `3.16% (316bps)`, `pctile_display` ends `· +0.18 SD (3y)`, plus `sd_display`. No change needed if the page already renders `current_display` and `pctile_display`.
