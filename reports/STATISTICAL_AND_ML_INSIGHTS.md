# Statistical Analysis & Machine Learning Insights

All results below are derived directly from [`models/ml_evaluation_summary.json`](../models/ml_evaluation_summary.json) and verified pipeline runs across `2008–2026`.

## 1. IPL Era & Scoring Trend Analysis (`2008–2026`)
- **Long-Term Run-Rate Inflation:** OLS linear regression across all `19` seasons shows a statistically significant increase of **`+0.0958` runs per over per year** ($R^2 = 0.6672$, $p = 1.98 \times 10^{-5}$).
- **Six-Hitting Explosion:** Average sixes per match increased by **`+0.4936` sixes/match per year** ($R^2 = 0.7801$), rising from `10.72` (`2008`) and `8.75` (`2011`) to **`19.27` sixes/match in `2026`**.
- **Impact Player Rule Shift (`2023–2026` vs `2008–2022`):**
  - Pre-Impact Player era (`2008–2022`) mean run rate: **`8.159` RPO**
  - Impact Player era (`2023–2026`) mean run rate: **`9.515` RPO**
  - **Welch's two-sample $t$-test:** $t = 6.5346$, $p = 0.0020$; **one-sided Mann-Whitney $U$ test:** $p = 0.0016$ — confirming a highly significant structural scoring regime shift.

## 2. Unsupervised Player Archetype Clustering (`K-Means` + `PCA` + `GMM`)
Qualified cohorts (`185` batters with `>= 15` innings and `>= 300` balls faced; `209` bowlers with `>= 15` spells, `>= 300` legal balls, and `>= 1` wicket; zero missing features) were standardized with `StandardScaler` and evaluated across `k = 2..7`.

### Batting Archetypes (`k = 3`, Silhouette = `0.2349`, PCA 2D Variance = `68.63%`)
| Cluster Label | Players (`n`) | Avg | SR | Boundary % | Dot % | Consistency | PP Share % | Death Share % | Representative Stars |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **Elite Run-Machines & High-Consistency Anchors** | `48` | `35.42` | `148.27` | `62.50%` | `32.92%` | `0.55` | `24.76%` | `23.35%` | `V Kohli`, `DA Warner`, `KL Rahul`, `AB de Villiers`, `MS Dhoni` |
| **Aggressive Powerplay Openers** | `62` | `28.06` | `135.17` | `65.44%` | `40.79%` | `0.52` | `52.77%` | `7.41%` | `RG Sharma`, `S Dhawan`, `CH Gayle`, `G Gambhir` |
| **Middle & Death Finishers / All-Rounders** | `75` | `22.49` | `128.43` | `55.88%` | `36.67%` | `0.50` | `11.28%` | `39.44%` | `KD Karthik`, `RA Jadeja`, `KA Pollard`, `GJ Maxwell` |

### Bowling Archetypes (`k = 3`, Silhouette = `0.2473`, GMM ARI = `0.7134`, PCA 2D Variance = `58.44%`)
| Cluster Label | Players (`n`) | Bowl Avg | Econ | Bowl SR | Dot % | PP Share % | Death Share % | Representative Stars |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **Strike Death & Impact Bowlers** | `108` | `28.41` | `8.67` | `19.69` | `39.76%` | `43.62%` | `29.37%` | `JJ Bumrah`, `SL Malinga`, `B Kumar`, `DJ Bravo`, `K Rabada` |
| **Economical Restrictors & Spinners** | `65` | `28.79` | `7.90` | `21.98` | `34.67%` | `14.00%` | `14.12%` | `YS Chahal`, `SP Narine`, `Rashid Khan`, `R Ashwin`, `RA Jadeja` |
| **High-Variance / Part-Time Options** | `36` | `42.81` | `8.73` | `29.84` | `34.15%` | `27.52%` | `17.07%` | `JH Kallis`, `Washington Sundar`, `S Nadeem` |

## 3. Cosine-Similarity Player Scouting Engine
- **Closest to `V Kohli`:** `SS Iyer` (`0.9665`), `KL Rahul` (`0.9642`), `Shubman Gill` (`0.9445`), `B Sai Sudharsan` (`0.9300`), `SK Raina` (`0.9166`).
- **Closest to `JJ Bumrah`:** **`SL Malinga` (`0.9774`)**, `DE Bollinger` (`0.9121`), `CH Morris` (`0.8691`), `NM Coulter-Nile` (`0.8583`), `B Kumar` (`0.8565`).

## 4. Chronological Next-Season Strike Rate Forecast & Honest Model Limitations
Evaluating consecutive season pairs (`min 100 balls/season`) with strict chronological splits (`Train <= 2022` `n=565`, `Validation 2023–2024` `n=97`, `Test 2025–2026` `n=102`) and train-only scaling:
- **Persistence Baseline (`pred = season_t SR`):** Validation MAE = `15.063`, Test MAE = **`17.731`** (95% bootstrap CI `[15.345, 20.277]`), Test $R^2 = -0.1872$.
- **Ridge Regression (`alpha=1.0`):** Validation MAE = `16.836`, Test MAE = `21.038` (95% CI `[17.886, 23.935]`), Test $R^2 = -0.6251$.
- **Random Forest Regressor:** Validation MAE = `17.038`, Test MAE = `21.377`, Test $R^2 = -0.6822$.

**Why This Negative Result Matters:** Single-season T20 batting strike rate suffers from (1) **distribution/regime shift** (`2023–2026` scoring surge pulls `<=2022`-trained regression models downward toward historical means) and (2) **high small-sample variance** within 14-match seasons. Consequently, unsupervised archetype clustering, Empirical Bayes shrinkage, and cosine similarity deliver far stronger, trustworthy sports analytics value than naive year-ahead supervised regression.
