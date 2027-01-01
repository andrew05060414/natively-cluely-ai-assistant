# Natively Vision Benchmark report

Generated 2026-11-23 15:14 IST. Machine: Apple M4, 16.0 GB unified, macOS 27.0. Labels frozen 2026-11-22T16:27:55+0530 (f1dd15ce9a0a82ff…).


## Leaderboard: screening120

| Config | Task | Images | OK | Code CER [95% CI] | Line exact | Critical recall | One-symbol line | Text recall | P50 | P95 | Peak RSS MB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `lightonocr3_08b_mlx_bf16` | transcribe | 120/120 | 100% | 0.094 [0.045–0.161] | 86% | 93% | 86% (n=22) | 66% | 13.5 s | 33.1 s | 2942 |
| `ppocrv6_medium_onnx` | ocr | 120/120 | 100% | 0.109 [0.058–0.170] | 81% | 94% | 68% (n=22) | 74% | 3770 ms | 6318 ms | 3956 |
| `indra_ocr_cpu` | ocr | 120/120 | 100% | 0.119 [0.082–0.176] | 62% | 87% | 50% (n=22) | 63% | 127 ms | 202 ms | 1264 |
| `ppocrv6_small_onnx` | ocr | 120/120 | 100% | 0.130 [0.066–0.199] | 78% | 91% | 68% (n=22) | 72% | 1025 ms | 1840 ms | 2373 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 120/120 | 100% | 0.132 [0.071–0.208] | 75% | 87% | 59% (n=22) | 63% | 5869 ms | 16.5 s | 2453 |
| `qwen35_4b_mlx_4bit` | extract | 120/120 | 100% | 0.134 [0.055–0.235] | 88% | 91% | 64% (n=22) | 11% | 37.3 s | 76.0 s | 4356 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 120/120 | 100% | 0.147 [0.093–0.215] | 76% | 89% | 77% (n=22) | 65% | 6709 ms | 15.5 s | 2356 |
| `applevision_accurate` | ocr | 120/120 | 100% | 0.154 [0.109–0.211] | 52% | 80% | 36% (n=22) | 61% | 86 ms | 119 ms | 2529 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 120/120 | 100% | 0.154 [0.092–0.233] | 75% | 87% | 82% (n=22) | 65% | 11.7 s | 25.4 s | 3311 |
| `ppocrv6_tiny_onnx` | ocr | 120/120 | 100% | 0.156 [0.102–0.221] | 51% | 85% | 36% (n=22) | 70% | 279 ms | 401 ms | 1764 |
| `ppocrv5_mobile_onnx` | ocr | 120/120 | 100% | 0.157 [0.115–0.213] | 41% | 83% | 18% (n=22) | 67% | 755 ms | 1242 ms | 2420 |
| `applevision_accurate_corr` | ocr | 120/120 | 100% | 0.162 [0.119–0.216] | 42% | 80% | 36% (n=22) | 61% | 102 ms | 139 ms | 2544 |
| `glmocr_mlx_8bit` | transcribe | 120/120 | 100% | 0.171 [0.069–0.302] | 83% | 89% | 77% (n=22) | 69% | 19.5 s | 53.8 s | 2129 |
| `ovisocr2_mlx_bf16` | transcribe | 120/120 | 100% | 0.187 [0.136–0.231] | 70% | 89% | 77% (n=22) | 73% | 10.2 s | 32.1 s | 3093 |
| `xiaomi_ocr0_mlx_bf16` | transcribe | 120/120 | 100% | 0.211 [0.112–0.320] | 73% | 89% | 64% (n=22) | 55% | 9027 ms | 20.8 s | 3042 |
| `qwen35_4b_mlx_4bit` | transcribe | 120/120 | 100% | 0.211 [0.176–0.245] | 91% | 98% | 91% (n=22) | 68% | 24.9 s | 63.0 s | 3590 |
| `mirage_dense_c01` | native | 120/120 | 100% | 0.309 [0.268–0.349] | 7% | 52% | 0% (n=22) | 51% | 250 ms | 455 ms | 556 |
| `qwen35_2b_mlx_4bit` | transcribe | 120/120 | 100% | 0.312 [0.232–0.429] | 66% | 75% | 77% (n=22) | 68% | 18.9 s | 64.7 s | 3291 |
| `mirage_dense` | native | 120/120 | 100% | 0.313 [0.273–0.356] | 7% | 51% | 0% (n=22) | 50% | 241 ms | 489 ms | 523 |
| `mirage_dense_tiles` | native | 120/120 | 100% | 0.327 [0.280–0.385] | 7% | 55% | 0% (n=22) | 51% | 452 ms | 1016 ms | 449 |
| `applevision_fast` | ocr | 120/120 | 100% | 0.401 [0.362–0.450] | 6% | 37% | 5% (n=22) | 46% | 36 ms | 65 ms | 2560 |
| `mirage_dense_c01_tiles` | native | 120/120 | 100% | 0.401 [0.351–0.455] | 6% | 53% | 0% (n=22) | 50% | 439 ms | 1032 ms | 482 |
| `qwen35_08b_mlx_4bit` | transcribe | 120/120 | 100% | 0.402 [0.303–0.508] | 54% | 69% | 36% (n=22) | 62% | 8541 ms | 38.9 s | 1890 |
| `lfm25vl16b_mlx_4bit` | transcribe | 120/120 | 100% | 0.408 [0.355–0.466] | 44% | 63% | 32% (n=22) | 49% | 7860 ms | 12.6 s | 2258 |
| `tesseract_psm11` | ocr | 120/120 | 100% | 0.419 [0.362–0.473] | 10% | 65% | 18% (n=22) | 54% | 351 ms | 756 ms | 184 |
| `paddleocrvl16_mlx_4bit` | transcribe | 120/120 | 100% | 0.422 [0.323–0.535] | 43% | 64% | 36% (n=22) | 50% | 6172 ms | 26.5 s | 1195 |
| `qwen35_2b_mlx_4bit` | extract | 120/120 | 100% | 0.424 [0.264–0.562] | 61% | 63% | 45% (n=22) | 8% | 27.1 s | 67.8 s | 3067 |
| `mirage_sdk_tiles` | native | 120/120 | 100% | 0.468 [0.424–0.518] | 3% | 41% | 0% (n=22) | 46% | 801 ms | 1873 ms | 451 |
| `tesseract_psm3` | ocr | 120/120 | 100% | 0.533 [0.441–0.635] | 8% | 50% | 0% (n=22) | 42% | 292 ms | 618 ms | 184 |
| `granitedocling_mlx` | transcribe | 120/120 | 100% | 0.570 [0.472–0.658] | 27% | 42% | 23% (n=22) | 46% | 5091 ms | 29.6 s | 1778 |
| `qwen35_08b_mlx_4bit` | extract | 120/120 | 100% | 0.579 [0.449–0.693] | 47% | 53% | 27% (n=22) | 5% | 10.9 s | 40.7 s | 2109 |
| `mineru25pro_mlx_bf16` | transcribe | 120/120 | 100% | 0.656 [0.545–0.759] | 27% | 41% | 23% (n=22) | 33% | 12.6 s | 15.8 s | 3124 |
| `tesseract_psm6` | ocr | 120/120 | 100% | 0.726 [0.644–0.805] | 3% | 31% | 5% (n=22) | 29% | 284 ms | 643 ms | 182 |
| `mirage_sdk` | native | 120/120 | 100% | 0.730 [0.682–0.767] | 2% | 16% | 0% (n=22) | 26% | 215 ms | 416 ms | 565 |
| `lfm2vl450m_mlx_4bit` | transcribe | 120/120 | 100% | 0.781 [0.750–0.813] | 2% | 8% | 0% (n=22) | 15% | 2983 ms | 20.5 s | 1079 |
| `lfm25vl16b_mlx_4bit` | extract | 120/120 | 100% | 0.870 [0.811–0.913] | 2% | 9% | 0% (n=22) | 2% | 10.5 s | 40.2 s | 2259 |
| `smolvlm2_256m_mlx` | transcribe | 2/120 | 100% | 0.891 [0.891–0.891] | 0% | 1% | 0% (n=1) | 0% | 2002 ms | 2229 ms | 1260 |
| `lightonocr3_08b_mlx_bf16` | extract | 3/120 | 100% | 0.940 [0.940–0.940] | 0% | 1% | 0% (n=1) | 49% | 18.9 s | 22.1 s | 1313 |
| `glmocr_mlx_8bit` | extract | 24/120 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 3% | 23.8 s | 57.8 s | 2463 |
| `granitedocling_mlx` | extract | 3/120 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 0% | 5523 ms | 27.0 s | 1370 |
| `lfm2vl450m_mlx_4bit` | extract | 24/120 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 2% | 3708 ms | 20.2 s | 1033 |
| `mineru25pro_mlx_bf16` | extract | 3/120 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 29% | 7815 ms | 10.7 s | 2883 |
| `ovisocr2_mlx_bf16` | extract | 3/120 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 100% (n=1) | 76% | 4880 ms | 68.4 s | 2357 |
| `paddleocrvl16_mlx_4bit` | extract | 3/120 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 100% (n=1) | 31% | 5802 ms | 25.6 s | 1134 |
| `xiaomi_ocr0_mlx_bf16` | extract | 3/120 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 0% | 9476 ms | 40.8 s | 2339 |

## Leaderboard: holdout400

| Config | Task | Images | OK | Code CER [95% CI] | Line exact | Critical recall | One-symbol line | Text recall | P50 | P95 | Peak RSS MB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `lightonocr3_08b_mlx_bf16` | transcribe | 400/400 | 100% | 0.073 [0.046–0.103] | 87% | 94% | 76% (n=58) | 70% | 11.8 s | 29.9 s | 3314 |
| `ppocrv6_small_onnx` | ocr | 400/400 | 100% | 0.094 [0.072–0.118] | 75% | 93% | 69% (n=58) | 75% | 806 ms | 1412 ms | 2749 |
| `ppocrv6_medium_onnx` | ocr | 400/400 | 100% | 0.101 [0.077–0.126] | 76% | 93% | 74% (n=58) | 77% | 3500 ms | 6210 ms | 4036 |
| `ppocrv6_tiny_onnx` | ocr | 400/400 | 100% | 0.108 [0.087–0.129] | 55% | 89% | 24% (n=58) | 73% | 238 ms | 359 ms | 1821 |
| `indra_ocr_cpu` | ocr | 400/400 | 100% | 0.114 [0.092–0.139] | 61% | 88% | 55% (n=58) | 67% | 140 ms | 230 ms | 1552 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 400/400 | 100% | 0.121 [0.084–0.158] | 80% | 89% | 76% (n=58) | 72% | 11.6 s | 29.1 s | 3311 |
| `applevision_accurate` | ocr | 400/400 | 100% | 0.164 [0.138–0.190] | 46% | 78% | 31% (n=58) | 65% | 93 ms | 136 ms | 2901 |
| `applevision_accurate_corr` | ocr | 400/400 | 100% | 0.179 [0.151–0.205] | 37% | 77% | 31% (n=58) | 64% | 104 ms | 149 ms | 3037 |
| `mirage_dense_c01` | native | 400/400 | 100% | 0.307 [0.289–0.329] | 6% | 53% | 0% (n=58) | 53% | 242 ms | 430 ms | 563 |
| `tesseract_psm11` | ocr | 400/400 | 100% | 0.376 [0.348–0.407] | 13% | 68% | 17% (n=58) | 61% | 276 ms | 677 ms | 193 |
| `applevision_fast` | ocr | 400/400 | 100% | 0.402 [0.373–0.433] | 7% | 35% | 3% (n=58) | 49% | 40 ms | 78 ms | 3481 |
| `glmocr_mlx_8bit` | transcribe | 20/400 | 100% | 0.076 [0.022–0.152] | 91% | 99% | 100% (n=2) | 68% | 25.9 s | 48.6 s | 1812 |
| `ppocrv5_mobile_onnx` | ocr | 20/400 | 100% | 0.099 [0.059–0.136] | 41% | 87% | 50% (n=2) | 72% | 747 ms | 1408 ms | 2420 |
| `qwen35_4b_mlx_4bit` | extract | 20/400 | 100% | 0.108 [0.059–0.155] | 94% | 98% | 50% (n=2) | 9% | 43.7 s | 110.2 s | 4136 |
| `qwen35_4b_mlx_4bit` | transcribe | 20/400 | 100% | 0.142 [0.094–0.200] | 87% | 98% | 50% (n=2) | 81% | 35.2 s | 102.5 s | 3559 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 20/400 | 100% | 0.169 [0.032–0.347] | 67% | 85% | 0% (n=2) | 63% | 7042 ms | 12.8 s | 2451 |
| `ovisocr2_mlx_bf16` | transcribe | 20/400 | 100% | 0.185 [0.113–0.253] | 70% | 90% | 0% (n=2) | 73% | 11.3 s | 32.1 s | 3065 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 20/400 | 100% | 0.187 [0.056–0.352] | 73% | 88% | 0% (n=2) | 64% | 6621 ms | 20.2 s | 2351 |
| `xiaomi_ocr0_mlx_bf16` | transcribe | 20/400 | 100% | 0.197 [0.116–0.277] | 72% | 92% | 0% (n=2) | 59% | 10.4 s | 30.7 s | 2960 |
| `qwen35_2b_mlx_4bit` | extract | 20/400 | 100% | 0.206 [0.064–0.431] | 80% | 86% | 50% (n=2) | 9% | 30.2 s | 85.8 s | 2965 |
| `lfm25vl16b_mlx_4bit` | transcribe | 20/400 | 100% | 0.233 [0.143–0.321] | 64% | 82% | 0% (n=2) | 49% | 8055 ms | 45.8 s | 2246 |
| `qwen35_08b_mlx_4bit` | transcribe | 20/400 | 100% | 0.279 [0.145–0.440] | 63% | 81% | 0% (n=2) | 60% | 12.7 s | 53.1 s | 1761 |
| `qwen35_2b_mlx_4bit` | transcribe | 20/400 | 100% | 0.279 [0.096–0.494] | 60% | 80% | 0% (n=2) | 75% | 27.5 s | 77.0 s | 3065 |
| `paddleocrvl16_mlx_4bit` | transcribe | 20/400 | 100% | 0.313 [0.124–0.510] | 41% | 71% | 0% (n=2) | 54% | 6544 ms | 11.8 s | 1129 |
| `mirage_dense` | native | 20/400 | 100% | 0.341 [0.230–0.519] | 2% | 49% | 0% (n=2) | 52% | 242 ms | 484 ms | 522 |
| `mirage_dense_tiles` | native | 20/400 | 100% | 0.385 [0.305–0.463] | 2% | 54% | 0% (n=2) | 55% | 439 ms | 857 ms | 449 |
| `mirage_dense_c01_tiles` | native | 20/400 | 100% | 0.427 [0.328–0.526] | 2% | 61% | 0% (n=2) | 55% | 490 ms | 841 ms | 479 |
| `mirage_sdk_tiles` | native | 20/400 | 100% | 0.482 [0.422–0.524] | 2% | 45% | 0% (n=2) | 47% | 892 ms | 2168 ms | 435 |
| `tesseract_psm3` | ocr | 20/400 | 100% | 0.504 [0.308–0.708] | 7% | 52% | 0% (n=2) | 48% | 355 ms | 875 ms | 184 |
| `mineru25pro_mlx_bf16` | transcribe | 20/400 | 100% | 0.565 [0.349–0.799] | 31% | 56% | 50% (n=2) | 38% | 12.9 s | 15.8 s | 3124 |
| `qwen35_08b_mlx_4bit` | extract | 20/400 | 100% | 0.580 [0.284–0.901] | 42% | 47% | 0% (n=2) | 5% | 12.1 s | 37.0 s | 1837 |
| `granitedocling_mlx` | transcribe | 20/400 | 100% | 0.698 [0.534–0.815] | 10% | 23% | 0% (n=2) | 40% | 4763 ms | 30.9 s | 1580 |
| `mirage_sdk` | native | 20/400 | 100% | 0.750 [0.620–0.863] | 0% | 17% | 0% (n=2) | 30% | 204 ms | 382 ms | 562 |
| `lfm2vl450m_mlx_4bit` | transcribe | 20/400 | 100% | 0.783 [0.705–0.839] | 3% | 9% | 0% (n=2) | 15% | 3127 ms | 19.7 s | 1067 |
| `lfm25vl16b_mlx_4bit` | extract | 20/400 | 100% | 0.811 [0.590–0.929] | 6% | 14% | 0% (n=2) | 2% | 11.4 s | 13.8 s | 2247 |
| `tesseract_psm6` | ocr | 20/400 | 100% | 0.846 [0.730–0.934] | 0% | 29% | 0% (n=2) | 36% | 353 ms | 865 ms | 182 |

## Leaderboard: smoke24

| Config | Task | Images | OK | Code CER [95% CI] | Line exact | Critical recall | One-symbol line | Text recall | P50 | P95 | Peak RSS MB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `qwen35_4b_mlx_4bit` | extract | 24/24 | 100% | 0.024 [0.000–0.073] | 99% | 100% | 100% (n=1) | 12% | 38.7 s | 74.1 s | 4356 |
| `ppocrv6_small_onnx` | ocr | 24/24 | 100% | 0.044 [0.016–0.076] | 87% | 98% | 100% (n=1) | 79% | 774 ms | 1429 ms | 2362 |
| `ppocrv6_tiny_onnx` | ocr | 24/24 | 100% | 0.068 [0.037–0.103] | 59% | 92% | 0% (n=1) | 72% | 255 ms | 344 ms | 1764 |
| `indra_ocr_cpu` | ocr | 24/24 | 100% | 0.069 [0.053–0.082] | 61% | 82% | 0% (n=1) | 63% | 112 ms | 184 ms | 1080 |
| `ppocrv6_medium_onnx` | ocr | 24/24 | 100% | 0.069 [0.036–0.103] | 87% | 98% | 100% (n=1) | 78% | 2942 ms | 6635 ms | 3765 |
| `xiaomi_ocr0_mlx_bf16` | transcribe | 24/24 | 100% | 0.076 [0.025–0.128] | 86% | 97% | 100% (n=1) | 47% | 9206 ms | 18.3 s | 2891 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 24/24 | 100% | 0.093 [0.018–0.190] | 85% | 96% | 100% (n=1) | 69% | 16.3 s | 35.4 s | 2942 |
| `ppocrv5_mobile_onnx` | ocr | 24/24 | 100% | 0.125 [0.088–0.168] | 46% | 85% | 0% (n=1) | 71% | 614 ms | 1127 ms | 2376 |
| `applevision_accurate` | ocr | 24/24 | 100% | 0.163 [0.072–0.273] | 45% | 69% | 0% (n=1) | 60% | 91 ms | 118 ms | 774 |
| `qwen35_2b_mlx_4bit` | extract | 24/24 | 100% | 0.171 [0.014–0.456] | 84% | 86% | 0% (n=1) | 7% | 20.8 s | 48.9 s | 3067 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 24/24 | 100% | 0.179 [0.019–0.364] | 63% | 90% | 100% (n=1) | 69% | 6667 ms | 15.2 s | 2356 |
| `applevision_accurate_corr` | ocr | 24/24 | 100% | 0.183 [0.091–0.295] | 35% | 78% | 0% (n=1) | 61% | 105 ms | 122 ms | 734 |
| `ovisocr2_mlx_bf16` | transcribe | 24/24 | 100% | 0.192 [0.105–0.275] | 69% | 86% | 100% (n=1) | 69% | 10.7 s | 29.0 s | 3093 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 24/24 | 100% | 0.193 [0.036–0.393] | 69% | 87% | 100% (n=1) | 66% | 5978 ms | 18.2 s | 2453 |
| `lightonocr3_08b_mlx_bf16` | transcribe | 24/24 | 100% | 0.215 [0.051–0.464] | 61% | 82% | 100% (n=1) | 64% | 11.0 s | 25.9 s | 3125 |
| `qwen35_4b_mlx_4bit` | transcribe | 24/24 | 100% | 0.220 [0.143–0.283] | 89% | 95% | 100% (n=1) | 60% | 23.6 s | 59.4 s | 2155 |
| `mirage_dense` | native | 24/24 | 100% | 0.262 [0.225–0.316] | 6% | 50% | 0% (n=1) | 60% | 233 ms | 365 ms | 515 |
| `mirage_dense_c01` | native | 24/24 | 100% | 0.286 [0.219–0.351] | 6% | 48% | 0% (n=1) | 57% | 228 ms | 382 ms | 556 |
| `mirage_dense_tiles` | native | 24/24 | 100% | 0.291 [0.227–0.352] | 3% | 52% | 0% (n=1) | 53% | 387 ms | 910 ms | 449 |
| `mirage_dense_c01_tiles` | native | 24/24 | 100% | 0.369 [0.315–0.429] | 2% | 52% | 0% (n=1) | 51% | 397 ms | 963 ms | 482 |
| `glmocr_mlx_8bit` | transcribe | 24/24 | 100% | 0.377 [0.146–0.686] | 52% | 64% | 0% (n=1) | 63% | 19.7 s | 53.7 s | 2129 |
| `qwen35_08b_mlx_4bit` | transcribe | 24/24 | 100% | 0.393 [0.193–0.645] | 52% | 67% | 0% (n=1) | 61% | 8265 ms | 22.7 s | 1890 |
| `qwen35_08b_mlx_4bit` | extract | 24/24 | 100% | 0.402 [0.123–0.722] | 64% | 70% | 0% (n=1) | 3% | 10.8 s | 21.3 s | 2109 |
| `mirage_sdk_tiles` | native | 24/24 | 100% | 0.423 [0.371–0.480] | 4% | 37% | 0% (n=1) | 53% | 744 ms | 1347 ms | 386 |
| `applevision_fast` | ocr | 24/24 | 100% | 0.433 [0.375–0.489] | 6% | 22% | 0% (n=1) | 49% | 38 ms | 58 ms | 701 |
| `qwen35_2b_mlx_4bit` | transcribe | 24/24 | 100% | 0.451 [0.232–0.668] | 49% | 61% | 100% (n=1) | 66% | 18.6 s | 72.2 s | 3291 |
| `tesseract_psm11` | ocr | 24/24 | 100% | 0.483 [0.363–0.603] | 8% | 68% | 0% (n=1) | 49% | 261 ms | 480 ms | 179 |
| `mineru25pro_mlx_bf16` | transcribe | 24/24 | 100% | 0.506 [0.253–0.757] | 54% | 58% | 100% (n=1) | 37% | 12.1 s | 15.5 s | 2724 |
| `lfm25vl16b_mlx_4bit` | transcribe | 24/24 | 100% | 0.527 [0.387–0.677] | 29% | 41% | 0% (n=1) | 46% | 7715 ms | 11.7 s | 2178 |
| `tesseract_psm3` | ocr | 24/24 | 100% | 0.560 [0.295–0.791] | 6% | 39% | 0% (n=1) | 35% | 274 ms | 468 ms | 180 |
| `granitedocling_mlx` | transcribe | 24/24 | 100% | 0.595 [0.356–0.810] | 18% | 34% | 0% (n=1) | 38% | 4342 ms | 29.5 s | 1778 |
| `paddleocrvl16_mlx_4bit` | transcribe | 24/24 | 100% | 0.657 [0.433–0.857] | 25% | 40% | 0% (n=1) | 52% | 6259 ms | 27.9 s | 1187 |
| `mirage_sdk` | native | 24/24 | 100% | 0.688 [0.627–0.752] | 3% | 16% | 0% (n=1) | 29% | 283 ms | 755 ms | 467 |
| `tesseract_psm6` | ocr | 24/24 | 100% | 0.804 [0.757–0.849] | 1% | 13% | 0% (n=1) | 30% | 261 ms | 471 ms | 175 |
| `lfm25vl16b_mlx_4bit` | extract | 24/24 | 100% | 0.832 [0.644–0.933] | 0% | 15% | 0% (n=1) | 2% | 10.5 s | 36.2 s | 2231 |
| `lfm2vl450m_mlx_4bit` | transcribe | 24/24 | 100% | 0.836 [0.771–0.900] | 0% | 7% | 0% (n=1) | 16% | 2816 ms | 20.7 s | 1011 |
| `glmocr_mlx_8bit` | extract | 24/24 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 3% | 23.8 s | 57.8 s | 2463 |
| `lfm2vl450m_mlx_4bit` | extract | 24/24 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 2% | 3708 ms | 20.2 s | 1033 |
| `smolvlm2_256m_mlx` | transcribe | 2/24 | 100% | 0.891 [0.891–0.891] | 0% | 1% | 0% (n=1) | 0% | 2002 ms | 2229 ms | 1260 |
| `lightonocr3_08b_mlx_bf16` | extract | 3/24 | 100% | 0.940 [0.940–0.940] | 0% | 1% | 0% (n=1) | 49% | 18.9 s | 22.1 s | 1313 |
| `granitedocling_mlx` | extract | 3/24 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 0% | 5523 ms | 27.0 s | 1370 |
| `mineru25pro_mlx_bf16` | extract | 3/24 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 29% | 7815 ms | 10.7 s | 2883 |
| `ovisocr2_mlx_bf16` | extract | 3/24 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 100% (n=1) | 76% | 4880 ms | 68.4 s | 2357 |
| `paddleocrvl16_mlx_4bit` | extract | 3/24 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 100% (n=1) | 31% | 5802 ms | 25.6 s | 1134 |
| `xiaomi_ocr0_mlx_bf16` | extract | 3/24 | 100% | 1.000 [1.000–1.000] | 0% | 0% | 0% (n=1) | 0% | 9476 ms | 40.8 s | 2339 |

## Replica of the user screenshot, line 6

`            while (nums[i] > 0 && nums[i] <= n && nums[nums[i] - 1] != nums[i]) {`

| Config | Task | base | mut1 | mut2 | mut3 |
|---|---|---|---|---|---|
| `applevision_accurate` | ocr | ✗ | ✗ | ✗ | ✗ |
| `applevision_accurate_corr` | ocr | ✗ | ✗ | ✗ | ✗ |
| `applevision_fast` | ocr | ✗ | ✗ | ✗ | ✗ |
| `glmocr_mlx_8bit` | extract | ✗ | – | – | – |
| `glmocr_mlx_8bit` | transcribe | ✗ | ✗ | ✗ | ✗ |
| `granitedocling_mlx` | extract | ✗ | – | – | – |
| `granitedocling_mlx` | transcribe | ✗ | ✓ | ✗ | ✗ |
| `indra_ocr_cpu` | ocr | ✗ | ✗ | ✗ | ✗ |
| `lfm25vl16b_mlx_4bit` | extract | ✗ | ✗ | ✗ | ✗ |
| `lfm25vl16b_mlx_4bit` | transcribe | ✗ | ✗ | ✗ | ✗ |
| `lfm2vl450m_mlx_4bit` | extract | ✗ | – | – | – |
| `lfm2vl450m_mlx_4bit` | transcribe | ✗ | ✗ | ✗ | ✗ |
| `lightonocr3_08b_mlx_bf16` | extract | ✗ | – | – | – |
| `lightonocr3_08b_mlx_bf16` | transcribe | ✓ | ✓ | ✓ | ✓ |
| `mineru25pro_mlx_bf16` | extract | ✗ | – | – | – |
| `mineru25pro_mlx_bf16` | transcribe | ✓ | ✓ | ✓ | ✓ |
| `mirage_dense` | native | ✗ | ✗ | ✗ | ✗ |
| `mirage_dense_c01` | native | ✗ | ✗ | ✗ | ✗ |
| `mirage_dense_c01_tiles` | native | ✗ | ✗ | ✗ | ✗ |
| `mirage_dense_tiles` | native | ✗ | ✗ | ✗ | ✗ |
| `mirage_sdk` | native | ✗ | ✗ | ✗ | ✗ |
| `mirage_sdk_tiles` | native | ✗ | ✗ | ✗ | ✗ |
| `ovisocr2_mlx_bf16` | extract | ✓ | – | – | – |
| `ovisocr2_mlx_bf16` | transcribe | ✓ | ✓ | ✓ | ✓ |
| `paddleocrvl16_mlx_4bit` | extract | ✓ | – | – | – |
| `paddleocrvl16_mlx_4bit` | transcribe | ✗ | ✗ | ✗ | ✗ |
| `ppocrv5_mobile_onnx` | ocr | ✗ | ✗ | ✗ | ✗ |
| `ppocrv6_medium_onnx` | ocr | ✓ | ✓ | ✓ | ✓ |
| `ppocrv6_small_onnx` | ocr | ✓ | ✓ | ✓ | ✗ |
| `ppocrv6_tiny_onnx` | ocr | ✗ | ✗ | ✗ | ✗ |
| `qwen35_08b_mlx_4bit` | extract | ✗ | ✗ | ✓ | ✗ |
| `qwen35_08b_mlx_4bit` | transcribe | ✗ | ✗ | ✗ | ✗ |
| `qwen35_2b_mlx_4bit` | extract | ✗ | ✗ | ✗ | ✗ |
| `qwen35_2b_mlx_4bit` | transcribe | ✓ | ✓ | ✓ | ✓ |
| `qwen35_4b_mlx_4bit` | extract | ✓ | ✓ | ✗ | ✓ |
| `qwen35_4b_mlx_4bit` | transcribe | ✓ | ✓ | ✓ | ✓ |
| `smolvlm2_256m_mlx` | transcribe | ✗ | – | – | – |
| `tesseract_psm11` | ocr | ✗ | ✗ | ✗ | ✗ |
| `tesseract_psm3` | ocr | ✗ | ✗ | ✗ | ✗ |
| `tesseract_psm6` | ocr | ✗ | ✗ | ✗ | ✗ |
| `xiaomi_ocr0_mlx_bf16` | extract | ✗ | – | – | – |
| `xiaomi_ocr0_mlx_bf16` | transcribe | ✓ | ✓ | ✓ | ✓ |

## persistent

```json
{
 "applevision_accurate|none": {
  "frames": 194,
  "ocr_calls_full": 194,
  "partial": 0,
  "reused": 0,
  "mean_reprocessed_frac": 1.0,
  "stale_frames": 0,
  "stale_rate_on_changed": 0.0,
  "missed_symbol_edits": 0,
  "symbol_edits": 7,
  "critical_line_correct": 1,
  "critical_line_correct_nocache": 1,
  "mean_gt_line_recall": 0.5323181710013145,
  "mean_agree_with_nocache": 1.0,
  "latency_all": {
   "n": 194,
   "p50": 82.28689600218786,
   "p90": 95.00431250635302,
   "p95": 96.00400240306044,
   "p99": 98.40173512813634,
   "mean": 83.89268662339765,
   "max": 231.25066599459387,
   "min": 64.09966599312611,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 82.65833300538361,
   "p90": 95.0139839987969,
   "p95": 96.36854120180942,
   "p99": 98.975680161966,
   "mean": 84.76118950962906,
   "max": 101.07916699780617,
   "min": 66.66391699400265,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 16275.181204939145
 },
 "applevision_accurate|exact_hash": {
  "frames": 194,
  "ocr_calls_full": 71,
  "partial": 0,
  "reused": 123,
  "mean_reprocessed_frac": 0.36597938144329895,
  "stale_frames": 0,
  "stale_rate_on_changed": 0.0,
  "missed_symbol_edits": 0,
  "symbol_edits": 7,
  "critical_line_correct": 1,
  "critical_line_correct_nocache": 1,
  "mean_gt_line_recall": 0.5323181710013145,
  "mean_agree_with_nocache": 1.0,
  "latency_all": {
   "n": 194,
   "p50": 4.200104500341695,
   "p90": 108.79014980309876,
   "p95": 134.8024084487406,
   "p99": 142.7608237590175,
   "mean": 42.77394653103535,
   "max": 143.0325840046862,
   "min": 2.7438340039225295,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 100.9303339960752,
   "p90": 135.18896700115874,
   "p95": 140.24329959356692,
   "p99": 142.99627032421995,
   "mean": 97.21409269737053,
   "max": 143.0325840046862,
   "min": 3.4715840010903776,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 8298.145627020858
 },
 "applevision_accurate|dhash_le2": {
  "frames": 194,
  "ocr_calls_full": 8,
  "partial": 0,
  "reused": 186,
  "mean_reprocessed_frac": 0.041237113402061855,
  "stale_frames": 108,
  "stale_rate_on_changed": 0.8301886792452831,
  "missed_symbol_edits": 7,
  "symbol_edits": 7,
  "critical_line_correct": 0,
  "critical_line_correct_nocache": 1,
  "mean_gt_line_recall": 0.5114643091021732,
  "mean_agree_with_nocache": 0.8451589193575425,
  "latency_all": {
   "n": 194,
   "p50": 1.5820419939700514,
   "p90": 3.9120419023674913,
   "p95": 4.111466454924084,
   "p99": 123.25117281652636,
   "mean": 6.335641969008535,
   "max": 135.2350000088336,
   "min": 1.1300409969408065,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 1.3689170009456575,
   "p90": 3.9094832056434825,
   "p95": 40.51004160719445,
   "p99": 124.02508184022736,
   "mean": 8.464197414863486,
   "max": 125.00662499223836,
   "min": 1.1492080084281042,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 1229.1145419876557
 },
 "applevision_accurate|diff_bands": {
  "frames": 194,
  "ocr_calls_full": 5,
  "partial": 66,
  "reused": 123,
  "mean_reprocessed_frac": 0.07623958327982645,
  "stale_frames": 0,
  "stale_rate_on_changed": 0.0,
  "missed_symbol_edits": 0,
  "symbol_edits": 7,
  "critical_line_correct": 0,
  "critical_line_correct_nocache": 1,
  "mean_gt_line_recall": 0.5113951103627209,
  "mean_agree_with_nocache": 0.784562756927102,
  "latency_all": {
   "n": 194,
   "p50": 12.899375004053582,
   "p90": 65.20687500014901,
   "p95": 84.62541490589501,
   "p99": 114.84392705562638,
   "mean": 30.19440931927523,
   "max": 129.0407909982605,
   "min": 9.438166001928039,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 42.58591700636316,
   "p90": 84.37755880586337,
   "p95": 110.97159140044823,
   "p99": 116.83712484198621,
   "mean": 51.70488043497141,
   "max": 119.36508301005233,
   "min": 10.718582998379134,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 5857.715407939395
 },
 "ppocrv6_tiny_onnx|none": {
  "frames": 194,
  "ocr_calls_full": 194,
  "partial": 0,
  "reused": 0,
  "mean_reprocessed_frac": 1.0,
  "stale_frames": 0,
  "stale_rate_on_changed": 0.0,
  "missed_symbol_edits": 0,
  "symbol_edits": 7,
  "critical_line_correct": 2,
  "critical_line_correct_nocache": 2,
  "mean_gt_line_recall": 0.7204275206576907,
  "mean_agree_with_nocache": 1.0,
  "latency_all": {
   "n": 194,
   "p50": 308.5071879904717,
   "p90": 341.48336620128254,
   "p95": 376.1432755505666,
   "p99": 380.33563625998795,
   "mean": 304.85661706143685,
   "max": 394.69237500452437,
   "min": 241.29362500389107,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 317.17666699842084,
   "p90": 348.68200779892504,
   "p95": 356.29021679924335,
   "p99": 385.31519368058065,
   "mean": 309.03658413087715,
   "max": 394.69237500452437,
   "min": 253.66829099948518,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 59142.183709918754
 },
 "ppocrv6_tiny_onnx|exact_hash": {
  "frames": 194,
  "ocr_calls_full": 71,
  "partial": 0,
  "reused": 123,
  "mean_reprocessed_frac": 0.36597938144329895,
  "stale_frames": 0,
  "stale_rate_on_changed": 0.0,
  "missed_symbol_edits": 0,
  "symbol_edits": 7,
  "critical_line_correct": 2,
  "critical_line_correct_nocache": 2,
  "mean_gt_line_recall": 0.7204275206576907,
  "mean_agree_with_nocache": 1.0,
  "latency_all": {
   "n": 194,
   "p50": 5.046666999987792,
   "p90": 341.66304989630595,
   "p95": 354.61593115032883,
   "p99": 366.62566556769883,
   "mean": 122.59658357209811,
   "max": 404.55262499745004,
   "min": 3.3297909976681694,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 326.86212498811074,
   "p90": 356.74344960425515,
   "p95": 364.24358319782186,
   "p99": 389.3122486810897,
   "mean": 297.4890291889611,
   "max": 404.55262499745004,
   "min": 3.657374996691942,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 23783.737212987035
 },
 "ppocrv6_tiny_onnx|dhash_le2": {
  "frames": 194,
  "ocr_calls_full": 8,
  "partial": 0,
  "reused": 186,
  "mean_reprocessed_frac": 0.041237113402061855,
  "stale_frames": 108,
  "stale_rate_on_changed": 0.8301886792452831,
  "missed_symbol_edits": 7,
  "symbol_edits": 7,
  "critical_line_correct": 0,
  "critical_line_correct_nocache": 2,
  "mean_gt_line_recall": 0.694422650294897,
  "mean_agree_with_nocache": 0.9081932428042533,
  "latency_all": {
   "n": 194,
   "p50": 2.0238750003045425,
   "p90": 4.021329300303479,
   "p95": 4.583742000249911,
   "p99": 324.13430237342254,
   "mean": 15.10893899523449,
   "max": 355.1295830111485,
   "min": 1.2917080020997673,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 2.041665997239761,
   "p90": 3.972482998506166,
   "p95": 115.59589200187435,
   "p99": 307.35193200525816,
   "mean": 19.216734283649856,
   "max": 324.04191700334195,
   "min": 1.2932499957969412,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 2931.134165075491
 },
 "ppocrv6_tiny_onnx|diff_bands": {
  "frames": 194,
  "ocr_calls_full": 5,
  "partial": 66,
  "reused": 123,
  "mean_reprocessed_frac": 0.07623958327982645,
  "stale_frames": 0,
  "stale_rate_on_changed": 0.0,
  "missed_symbol_edits": 0,
  "symbol_edits": 7,
  "critical_line_correct": 1,
  "critical_line_correct_nocache": 2,
  "mean_gt_line_recall": 0.6647938010251069,
  "mean_agree_with_nocache": 0.8622106135269523,
  "latency_all": {
   "n": 194,
   "p50": 14.583937503630295,
   "p90": 108.34886620141347,
   "p95": 214.50028759645625,
   "p99": 308.58441625721747,
   "mean": 49.2415936026463,
   "max": 352.24066699447576,
   "min": 10.702791987569071,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "latency_changed_frames": {
   "n": 53,
   "p50": 66.95766700431705,
   "p90": 193.03572500066366,
   "p95": 256.5887913980987,
   "p99": 274.1648769949097,
   "mean": 89.37484662148461,
   "max": 277.0600419898983,
   "min": 12.020750000374392,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "total_ms": 9552.869158913381
 }
}
```

## pipelines

```json
{
 "parallel[applevision_accurate||ppocrv6_tiny_onnx]": {
  "a": "applevision_accurate",
  "b": "ppocrv6_tiny_onnx",
  "n": 60,
  "serial": {
   "n": 60,
   "p50": 450.3922084986698,
   "p90": 567.1004294068553,
   "p95": 595.1713624992408,
   "p99": 745.0001060395144,
   "mean": 459.6703944012309,
   "max": 884.2891250096727,
   "min": 264.7207499976503,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "parallel2": {
   "n": 60,
   "p50": 373.32470849651145,
   "p90": 434.5761452044826,
   "p95": 499.838016644935,
   "p99": 669.6986301186548,
   "mean": 374.4634604168823,
   "max": 756.5842909971252,
   "min": 191.70133299485315,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "a_alone": {
   "n": 60,
   "p50": 111.56231250788551,
   "p90": 148.75092440342996,
   "p95": 155.73549135442587,
   "p99": 174.9810070004605,
   "mean": 117.88111945134006,
   "max": 179.30954199982807,
   "min": 85.07433399790898,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "b_alone": {
   "n": 60,
   "p50": 327.79197950003436,
   "p90": 414.0787255993928,
   "p95": 446.38391490152566,
   "p99": 562.6616379956241,
   "mean": 328.98969165083446,
   "max": 699.805957992794,
   "min": 161.2931249983376,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "note": "serial and parallel measured alternately on the same image (order fixed: serial then parallel)"
 },
 "parallel[applevision_accurate||ppocrv6_small_onnx]": {
  "a": "applevision_accurate",
  "b": "ppocrv6_small_onnx",
  "n": 60,
  "serial": {
   "n": 60,
   "p50": 1212.4894584994763,
   "p90": 1435.5137788981665,
   "p95": 1633.1907545099964,
   "p99": 2358.4137950015424,
   "mean": 1212.2018875505698,
   "max": 2444.7526250005467,
   "min": 656.8494170060148,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "parallel2": {
   "n": 60,
   "p50": 1158.9242500049295,
   "p90": 1359.8457457934273,
   "p95": 1461.3354267472457,
   "p99": 2289.9209782449175,
   "mean": 1148.8023687665798,
   "max": 2362.2541669901693,
   "min": 596.8598339968594,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "a_alone": {
   "n": 60,
   "p50": 115.02395850402536,
   "p90": 147.62934199970914,
   "p95": 157.4681416932435,
   "p99": 173.08304152567868,
   "mean": 120.52914516583162,
   "max": 176.54683299770113,
   "min": 88.28041699598543,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "b_alone": {
   "n": 60,
   "p50": 1079.818937498203,
   "p90": 1296.2468336030724,
   "p95": 1495.3272461447339,
   "p99": 2205.3561974373583,
   "mean": 1079.0288388818833,
   "max": 2262.807791994419,
   "min": 555.3314169956138,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "note": "serial and parallel measured alternately on the same image (order fixed: serial then parallel)"
 },
 "parallel[applevision_accurate||mirage_dense_c01]": {
  "a": "applevision_accurate",
  "b": "mirage_dense_c01",
  "n": 60,
  "serial": {
   "n": 60,
   "p50": 478.23822899954394,
   "p90": 619.3212420068448,
   "p95": 668.1079562462401,
   "p99": 695.8599275625602,
   "mean": 486.6658929839711,
   "max": 699.5839580049505,
   "min": 279.91383300104644,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "parallel2": {
   "n": 60,
   "p50": 418.8567089950084,
   "p90": 541.2835206050659,
   "p95": 579.6296955020806,
   "p99": 638.6570217156259,
   "mean": 419.93061956600286,
   "max": 646.0519589891192,
   "min": 226.42999999516178,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "a_alone": {
   "n": 60,
   "p50": 108.61320849653566,
   "p90": 138.64882470661541,
   "p95": 149.02824759483335,
   "p99": 165.13319325167686,
   "mean": 114.01860831635229,
   "max": 167.60241700103506,
   "min": 82.60220898955595,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "b_alone": {
   "n": 60,
   "p50": 361.7803334927885,
   "p90": 469.59363690402824,
   "p95": 502.716904454428,
   "p99": 570.6963210318645,
   "mean": 360.1270910000797,
   "max": 576.9839999993565,
   "min": 180.36470799415838,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "note": "serial and parallel measured alternately on the same image (order fixed: serial then parallel)"
 }
}
```

## router

```json
{
 "A": "applevision_accurate",
 "B": "ppocrv6_small_onnx",
 "V": "lightonocr3_08b_mlx_bf16",
 "features": [
  "code_share",
  "conf_mean_a",
  "conf_min_a",
  "conf_min_b",
  "disagree_code",
  "empty",
  "gutter",
  "has_code",
  "lookalike_rows",
  "low_conf_b",
  "megapixels",
  "n_lines",
  "text_h_med"
 ],
 "model": {
  "w": [
   0.47757604205590637,
   -0.5268996671522573,
   -0.9029380677590776,
   -0.32730637198310675,
   0.0846012680932212,
   0.7176909240986504,
   0.10269558767004375,
   -0.2573622869511764,
   0.08497258921940073,
   0.3460727317483445,
   -0.07708373600813084,
   1.0436229422557246,
   0.3214316284125909
  ],
  "b": 2.294501516493803,
  "mu": [
   0.11325649286129753,
   0.9875167710229366,
   0.8610000020265579,
   0.6947047613934783,
   0.20309586182651196,
   0.03,
   0.22,
   0.47,
   0.21,
   0.045046196352630234,
   3.114438600000002,
   29.41,
   16.455443450966616
  ],
  "sd": [
   0.12158133697215306,
   0.03995488091179811,
   0.271990805488317,
   0.2908547272259714,
   0.30146032169123504,
   0.17058722209231972,
   0.41424630454416017,
   0.4990991895387114,
   0.5156549243741496,
   0.0696403678107398,
   1.6815003661688692,
   20.556796930482957,
   3.814352741090557
  ]
 },
 "threshold_dev": 0.37360099999999996,
 "dev_at_t": {
  "coverage": 0.02,
  "false_accept_rate": 0.0,
  "false_accepts": 0,
  "accepted": 2,
  "n": 100,
  "base_unacceptable": 0.81
 },
 "holdout_at_t": {
  "coverage": 0.06,
  "false_accept_rate": 0.5833333333333334,
  "false_accepts": 14,
  "accepted": 24,
  "n": 400,
  "base_unacceptable": 0.7825
 },
 "holdout_curve": [
  {
   "t": 0.0,
   "coverage": 0.0,
   "false_accept_rate": 0.0,
   "false_accepts": 0,
   "accepted": 0,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.05,
   "coverage": 0.0,
   "false_accept_rate": 0.0,
   "false_accepts": 0,
   "accepted": 0,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.1,
   "coverage": 0.0,
   "false_accept_rate": 0.0,
   "false_accepts": 0,
   "accepted": 0,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.15,
   "coverage": 0.0,
   "false_accept_rate": 0.0,
   "false_accepts": 0,
   "accepted": 0,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.2,
   "coverage": 0.0025,
   "false_accept_rate": 1.0,
   "false_accepts": 1,
   "accepted": 1,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.25,
   "coverage": 0.005,
   "false_accept_rate": 1.0,
   "false_accepts": 2,
   "accepted": 2,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.3,
   "coverage": 0.02,
   "false_accept_rate": 0.5,
   "false_accepts": 4,
   "accepted": 8,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.35,
   "coverage": 0.045,
   "false_accept_rate": 0.5555555555555556,
   "false_accepts": 10,
   "accepted": 18,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.4,
   "coverage": 0.075,
   "false_accept_rate": 0.6,
   "false_accepts": 18,
   "accepted": 30,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.45,
   "coverage": 0.115,
   "false_accept_rate": 0.6086956521739131,
   "false_accepts": 28,
   "accepted": 46,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.5,
   "coverage": 0.1775,
   "false_accept_rate": 0.6056338028169014,
   "false_accepts": 43,
   "accepted": 71,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.55,
   "coverage": 0.205,
   "false_accept_rate": 0.6219512195121951,
   "false_accepts": 51,
   "accepted": 82,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.6,
   "coverage": 0.2375,
   "false_accept_rate": 0.6105263157894737,
   "false_accepts": 58,
   "accepted": 95,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.65,
   "coverage": 0.2825,
   "false_accept_rate": 0.6283185840707964,
   "false_accepts": 71,
   "accepted": 113,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.7,
   "coverage": 0.3375,
   "false_accept_rate": 0.6666666666666666,
   "false_accepts": 90,
   "accepted": 135,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.75,
   "coverage": 0.4075,
   "false_accept_rate": 0.6687116564417178,
   "false_accepts": 109,
   "accepted": 163,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.8,
   "coverage": 0.4725,
   "false_accept_rate": 0.6507936507936508,
   "false_accepts": 123,
   "accepted": 189,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.85,
   "coverage": 0.5325,
   "false_accept_rate": 0.6525821596244131,
   "false_accepts": 139,
   "accepted": 213,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.9,
   "coverage": 0.595,
   "false_accept_rate": 0.6596638655462185,
   "false_accepts": 157,
   "accepted": 238,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 0.95,
   "coverage": 0.68,
   "false_accept_rate": 0.6875,
   "false_accepts": 187,
   "accepted": 272,
   "n": 400,
   "base_unacceptable": 0.7825
  },
  {
   "t": 1.0,
   "coverage": 1.0,
   "false_accept_rate": 0.7825,
   "false_accepts": 313,
   "accepted": 400,
   "n": 400,
   "base_unacceptable": 0.7825
  }
 ],
 "label": "unacceptable = code CER>0.02 or wrong critical line or (no code) line recall<0.85",
 "pipelines_dev": {
  "ocr_only[applevision_accurate]": {
   "n": 100,
   "mean_quality_err": 0.3266577745217858,
   "unacceptable_rate": 0.81,
   "escalated": null,
   "latency": {
    "p50": 86.01552050095052,
    "p90": 112.94385060318746,
    "p95": 118.87445240208763,
    "mean": 85.39345955985482
   }
  },
  "ocr_only[ppocrv6_small_onnx]": {
   "n": 100,
   "mean_quality_err": 0.22654168280606068,
   "unacceptable_rate": 0.53,
   "escalated": null,
   "latency": {
    "p50": 999.3224584977725,
    "p90": 1552.3645249952096,
    "p95": 1744.3001562438437,
    "mean": 992.845339600899
   }
  },
  "oracle_best_of[applevision_accurate,ppocrv6_small_onnx] (upper bound, not deployable)": {
   "n": 100,
   "mean_quality_err": 0.2032966189662271,
   "unacceptable_rate": 0.52,
   "escalated": null,
   "latency": {
    "p50": 1097.3674794950057,
    "p90": 1651.8102705973433,
    "p95": 1854.0798547866868,
    "mean": 1078.2387991607538
   }
  },
  "gate[applevision_accurate->ppocrv6_small_onnx] t=0.374": {
   "n": 100,
   "mean_quality_err": 0.22511311137748927,
   "unacceptable_rate": 0.53,
   "escalated": 0.98,
   "latency": {
    "p50": 1065.3850829985458,
    "p90": 1651.8102705973433,
    "p95": 1854.0798547866868,
    "mean": 1058.0588374908257
   }
  },
  "vlm_only[lightonocr3_08b_mlx_bf16]": {
   "n": 100,
   "mean_quality_err": 0.2586877399263267,
   "unacceptable_rate": 0.48,
   "escalated": null,
   "latency": {
    "p50": 13389.80016700225,
    "p90": 24814.778921498513,
    "p95": 31188.20770769452,
    "mean": 14388.908770359703
   }
  },
  "gate[applevision_accurate->lightonocr3_08b_mlx_bf16] t=0.374": {
   "n": 100,
   "mean_quality_err": 0.2586877399263267,
   "unacceptable_rate": 0.48,
   "escalated": 0.98,
   "latency": {
    "p50": 13463.48033400136,
    "p90": 24922.49364620366,
    "p95": 31326.596060441076,
    "mean": 14280.18156033955
   }
  }
 },
 "pipelines_holdout": {
  "ocr_only[applevision_accurate]": {
   "n": 400,
   "mean_quality_err": 0.28354841827993316,
   "unacceptable_rate": 0.7825,
   "escalated": null,
   "latency": {
    "p50": 92.62860449234722,
    "p90": 125.14749109832339,
    "p95": 136.03148604670423,
    "mean": 93.14504114256124
   }
  },
  "ocr_only[ppocrv6_small_onnx]": {
   "n": 400,
   "mean_quality_err": 0.19108503447178532,
   "unacceptable_rate": 0.555,
   "escalated": null,
   "latency": {
    "p50": 805.5538749977131,
    "p90": 1257.217679107271,
    "p95": 1412.3287976020933,
    "mean": 813.8657075903393
   }
  },
  "oracle_best_of[applevision_accurate,ppocrv6_small_onnx] (upper bound, not deployable)": {
   "n": 400,
   "mean_quality_err": 0.17235995827995879,
   "unacceptable_rate": 0.535,
   "escalated": null,
   "latency": {
    "p50": 900.6904165071319,
    "p90": 1365.346386798774,
    "p95": 1545.6263723070138,
    "mean": 907.0107487329005
   }
  },
  "gate[applevision_accurate->ppocrv6_small_onnx] t=0.374": {
   "n": 400,
   "mean_quality_err": 0.20190946296726645,
   "unacceptable_rate": 0.58,
   "escalated": 0.94,
   "latency": {
    "p50": 887.6962704889593,
    "p90": 1365.346386798774,
    "p95": 1545.6263723070138,
    "mean": 871.8565689402385
   }
  },
  "vlm_only[lightonocr3_08b_mlx_bf16]": {
   "n": 400,
   "mean_quality_err": 0.22318130350741014,
   "unacceptable_rate": 0.45,
   "escalated": null,
   "latency": {
    "p50": 11795.576625008835,
    "p90": 22687.353204388637,
    "p95": 29946.44596220456,
    "mean": 13876.866812934859
   }
  },
  "gate[applevision_accurate->lightonocr3_08b_mlx_bf16] t=0.374": {
   "n": 400,
   "mean_quality_err": 0.22695469532027565,
   "unacceptable_rate": 0.4625,
   "escalated": 0.94,
   "latency": {
    "p50": 11801.417520997347,
    "p90": 22792.080041579902,
    "p95": 30064.791717842272,
    "mean": 13398.163285945011
   }
  }
 }
}
```

## sustained

```json
{
 "applevision_accurate": {
  "config": "applevision_accurate",
  "task": "ocr",
  "minutes": 12.0,
  "requests": 7488,
  "ok": 7488,
  "passes": 374,
  "latency_all": {
   "n": 7488,
   "p50": 90.873166504025,
   "p90": 125.68211629986763,
   "p95": 135.5417312537611,
   "p99": 145.09333828595118,
   "mean": 91.92823413657909,
   "max": 218.9150839985814,
   "min": 27.774208996561356,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "first_pass": {
   "n": 20,
   "p50": 90.71127050265204,
   "p90": 124.72844999283555,
   "p95": 143.64317919025785,
   "p99": 203.86070303691656,
   "mean": 95.26899389820755,
   "max": 218.9150839985814,
   "min": 30.99604199815076,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "last_pass": {
   "n": 20,
   "p50": 95.94847900007153,
   "p90": 125.00236720079556,
   "p95": 129.6485952094372,
   "p99": 144.3839190479775,
   "mean": 94.99595425077132,
   "max": 148.06775000761263,
   "min": 28.44691700011026,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "slowdown_last_vs_first_p50": 1.0577349260835938,
  "thermal_warning_seen": false,
  "performance_warning_seen": false,
  "max_idle_gap_s": 0.03815843872143887,
  "valid": true,
  "invalid_reason": null,
  "load": {
   "load_ms": 9.872167007415555,
   "spawn_to_ready_ms": 30.03879199968651,
   "rss_after_load": 294912
  }
 },
 "ppocrv6_small_onnx": {
  "config": "ppocrv6_small_onnx",
  "task": "ocr",
  "minutes": 12.0,
  "requests": 911,
  "ok": 911,
  "passes": 45,
  "latency_all": {
   "n": 911,
   "p50": 865.7944589940598,
   "p90": 1121.351167006651,
   "p95": 1488.8122084958013,
   "p99": 2166.3263125068625,
   "mean": 784.6962006375393,
   "max": 2238.239832993713,
   "min": 222.03879200969823,
   "p99_reliable": true,
   "p95_reliable": true
  },
  "first_pass": {
   "n": 20,
   "p50": 706.2595414899988,
   "p90": 900.8345285998075,
   "p95": 978.510875299981,
   "p99": 1637.1642414687074,
   "mean": 671.9527561988798,
   "max": 1801.8275830108905,
   "min": 222.03879200969823,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "last_pass": {
   "n": 20,
   "p50": 899.2190419958206,
   "p90": 1135.4551288954099,
   "p95": 1239.5337169895363,
   "p99": 1981.9803770053827,
   "mean": 817.2882000500977,
   "max": 2167.592042009346,
   "min": 271.3839170028223,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "slowdown_last_vs_first_p50": 1.2732133007346482,
  "thermal_warning_seen": false,
  "performance_warning_seen": false,
  "max_idle_gap_s": 0.0456677947222488,
  "valid": true,
  "invalid_reason": null,
  "load": {
   "load_ms": 616.0609590006061,
   "spawn_to_ready_ms": 635.9904580021976,
   "rss_after_load": 147079168
  }
 },
 "lightonocr3_08b_mlx_bf16": {
  "config": "lightonocr3_08b_mlx_bf16",
  "task": "transcribe",
  "minutes": 12.0,
  "requests": 41,
  "ok": 41,
  "passes": 2,
  "latency_all": {
   "n": 41,
   "p50": 17982.307791011408,
   "p90": 32328.558000008343,
   "p95": 35479.1533749958,
   "p99": 45386.102583195316,
   "mean": 17607.458977584538,
   "max": 45422.832499985816,
   "min": 3343.2310830103233,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "first_pass": {
   "n": 20,
   "p50": 16983.09570849233,
   "p90": 31813.685649709085,
   "p95": 35971.7460916465,
   "p99": 43459.155384736936,
   "mean": 17538.640091648267,
   "max": 45331.007708009565,
   "min": 3343.2310830103233,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "last_pass": {
   "n": 20,
   "p50": 17076.7038535123,
   "p90": 32625.131654206783,
   "p95": 35800.721439892375,
   "p99": 43498.41028796711,
   "mean": 17564.78386450035,
   "max": 45422.832499985816,
   "min": 3448.0395409918856,
   "p99_reliable": false,
   "p95_reliable": true
  },
  "slowdown_last_vs_first_p50": 1.0055118422828626,
  "thermal_warning_seen": false,
  "performance_warning_seen": false,
  "max_idle_gap_s": 0.2675317433895543,
  "valid": true,
  "invalid_reason": null,
  "load": {
   "load_ms": 5316.832334006904,
   "spawn_to_ready_ms": 5360.666624997975,
   "rss_after_load": 841515008
  }
 }
}
```

## downstream

```json
{
 "reasoner": {
  "repo": "mlx-community/Qwen3.5-4B-4bit",
  "revision": null,
  "runtime": "mlx-vlm text-only",
  "temperature": 0,
  "enable_thinking": false,
  "system": "You answer questions about a computer screen using ONLY the screen extraction provided. Copy code, numbers and labels exactly as they appear in the extraction. If the extraction does not contain the answer, reply exactly: unknown. Reply with the answer only, no explanation."
 },
 "results": {
  "gt_text": {
   "n": 361,
   "accuracy": 0.7119113573407202,
   "ci95": [
    0.6631557222261883,
    0.7562043507479461
   ],
   "reasoner_latency": {
    "n": 361,
    "p50": 2024.2823339940514,
    "p90": 2673.086750000948,
    "p95": 3368.4581669804174,
    "p99": 4550.356983207157,
    "mean": 1939.0860988970212,
    "max": 7057.3070000100415,
    "min": 548.8748330099043,
    "p99_reliable": true,
    "p95_reliable": true
   },
   "by_question_type": {
    "exact_reading": {
     "n": 115,
     "acc": 0.6956521739130435
    },
    "field": {
     "n": 94,
     "acc": 0.9468085106382979
    },
    "expected_vs_actual": {
     "n": 30,
     "acc": 0.9333333333333333
    },
    "predict_output": {
     "n": 4,
     "acc": 1.0
    },
    "diagnosis": {
     "n": 30,
     "acc": 0.8666666666666667
    },
    "count": {
     "n": 4,
     "acc": 0.75
    },
    "graph_relationship": {
     "n": 66,
     "acc": 0.21212121212121213
    },
    "chart": {
     "n": 7,
     "acc": 0.2857142857142857
    },
    "table": {
     "n": 11,
     "acc": 1.0
    }
   }
  },
  "lightonocr3_08b_mlx_bf16__ocrctx_ppocrv6_small__transcribe": {
   "n": 361,
   "accuracy": 0.7008310249307479,
   "ci95": [
    0.6516827739229385,
    0.745749974974117
   ],
   "reasoner_latency": {
    "n": 361,
    "p50": 2117.7915830048732,
    "p90": 3718.7600409961306,
    "p95": 4332.316790998448,
    "p99": 6157.404700200997,
    "mean": 2297.291741792694,
    "max": 6947.83095800085,
    "min": 687.9662499995902,
    "p99_reliable": true,
    "p95_reliable": true
   },
   "by_question_type": {
    "exact_reading": {
     "n": 115,
     "acc": 0.4260869565217391
    },
    "field": {
     "n": 94,
     "acc": 0.9148936170212766
    },
    "expected_vs_actual": {
     "n": 30,
     "acc": 0.9333333333333333
    },
    "predict_output": {
     "n": 4,
     "acc": 1.0
    },
    "diagnosis": {
     "n": 30,
     "acc": 0.7666666666666667
    },
    "count": {
     "n": 4,
     "acc": 0.5
    },
    "graph_relationship": {
     "n": 66,
     "acc": 0.6666666666666666
    },
    "chart": {
     "n": 7,
     "acc": 0.8571428571428571
    },
    "table": {
     "n": 11,
     "acc": 1.0
    }
   }
  },
  "lightonocr3_08b_mlx_bf16__transcribe": {
   "n": 361,
   "accuracy": 0.6786703601108033,
   "ci95": [
    0.6288330257949862,
    0.7247450749479115
   ],
   "reasoner_latency": {
    "n": 361,
    "p50": 2133.3811660006177,
    "p90": 3828.37937498698,
    "p95": 4193.376999988686,
    "p99": 6028.610424802172,
    "mean": 2389.3035057860548,
    "max": 6804.737792001106,
    "min": 554.3551669979934,
    "p99_reliable": true,
    "p95_reliable": true
   },
   "by_question_type": {
    "exact_reading": {
     "n": 115,
     "acc": 0.4
    },
    "field": {
     "n": 94,
     "acc": 0.8723404255319149
    },
    "expected_vs_actual": {
     "n": 30,
     "acc": 0.9
    },
    "predict_output": {
     "n": 4,
     "acc": 1.0
    },
    "diagnosis": {
     "n": 30,
     "acc": 0.7
    },
    "count": {
     "n": 4,
     "acc": 0.75
    },
    "graph_relationship": {
     "n": 66,
     "acc": 0.696969696969697
    },
    "chart": {
     "n": 7,
     "acc": 0.7142857142857143
    },
    "table": {
     "n": 11,
     "acc": 1.0
    }
   }
  },
  "ppocrv6_small_onnx__ocr": {
   "n": 361,
   "accuracy": 0.6011080332409973,
   "ci95": [
    0.5497854085805333,
    0.6503014236228121
   ],
   "reasoner_latency": {
    "n": 361,
    "p50": 1924.1090420109686,
    "p90": 2496.82825000491,
    "p95": 3263.7051249912474,
    "p99": 3932.922307989791,
    "mean": 1866.9072731800823,
    "max": 6996.818417013856,
    "min": 572.2559590067249,
    "p99_reliable": true,
    "p95_reliable": true
   },
   "by_question_type": {
    "exact_reading": {
     "n": 115,
     "acc": 0.28695652173913044
    },
    "field": {
     "n": 94,
     "acc": 0.925531914893617
    },
    "expected_vs_actual": {
     "n": 30,
     "acc": 0.9
    },
    "predict_output": {
     "n": 4,
     "acc": 1.0
    },
    "diagnosis": {
     "n": 30,
     "acc": 0.7666666666666667
    },
    "count": {
     "n": 4,
     "acc": 0.5
    },
    "graph_relationship": {
     "n": 66,
     "acc": 0.48484848484848486
    },
    "chart": {
     "n": 7,
     "acc": 0.14285714285714285
    },
    "table": {
     "n": 11,
     "acc": 0.7272727272727273
    }
   }
  },
  "indra_ocr_cpu__ocr": {
   "n": 361,
   "accuracy": 0.5678670360110804,
   "ci95": [
    0.5163155563175236,
    0.6179893036545848
   ],
   "reasoner_latency": {
    "n": 361,
    "p50": 1943.16650001565,
    "p90": 2471.097125002416,
    "p95": 3192.2617920208722,
    "p99": 3865.1967165933456,
    "mean": 1827.4665727234772,
    "max": 6794.708125002217,
    "min": 552.0408340089489,
    "p99_reliable": true,
    "p95_reliable": true
   },
   "by_question_type": {
    "exact_reading": {
     "n": 115,
     "acc": 0.3217391304347826
    },
    "field": {
     "n": 94,
     "acc": 0.9148936170212766
    },
    "expected_vs_actual": {
     "n": 30,
     "acc": 0.8666666666666667
    },
    "predict_output": {
     "n": 4,
     "acc": 1.0
    },
    "diagnosis": {
     "n": 30,
     "acc": 0.7666666666666667
    },
    "count": {
     "n": 4,
     "acc": 0.5
    },
    "graph_relationship": {
     "n": 66,
     "acc": 0.2727272727272727
    },
    "chart": {
     "n": 7,
     "acc": 0.2857142857142857
    },
    "table": {
     "n": 11,
     "acc": 0.6363636363636364
    }
   }
  },
  "applevision_accurate__ocr": {
   "n": 361,
   "accuracy": 0.5263157894736842,
   "ci95": [
    0.4748023807556517,
    0.5772750139274108
   ],
   "reasoner_latency": {
    "n": 361,
    "p50": 1867.8730410174467,
    "p90": 2504.6364169975277,
    "p95": 3377.1167090162635,
    "p99": 4057.4668586079492,
    "mean": 1827.782949196514,
    "max": 6562.762874993496,
    "min": 541.9001669797581,
    "p99_reliable": true,
    "p95_reliable": true
   },
   "by_question_type": {
    "exact_reading": {
     "n": 115,
     "acc": 0.3565217391304348
    },
    "field": {
     "n": 94,
     "acc": 0.7659574468085106
    },
    "expected_vs_actual": {
     "n": 30,
     "acc": 0.8333333333333334
    },
    "predict_output": {
     "n": 4,
     "acc": 1.0
    },
    "diagnosis": {
     "n": 30,
     "acc": 0.6666666666666666
    },
    "count": {
     "n": 4,
     "acc": 0.5
    },
    "graph_relationship": {
     "n": 66,
     "acc": 0.2878787878787879
    },
    "chart": {
     "n": 7,
     "acc": 0.0
    },
    "table": {
     "n": 11,
     "acc": 0.6363636363636364
    }
   }
  },
  "none": {
   "n": 361,
   "accuracy": 0.00554016620498615,
   "ci95": [
    0.0015205986757415666,
    0.019972564384611202
   ],
   "reasoner_latency": {
    "n": 361,
    "p50": 559.644083987223,
    "p90": 701.4503750251606,
    "p95": 709.706791996723,
    "p99": 724.1068831877783,
    "mean": 589.479547806137,
    "max": 750.9848750196397,
    "min": 485.98179197870195,
    "p99_reliable": true,
    "p95_reliable": true
   },
   "by_question_type": {
    "exact_reading": {
     "n": 115,
     "acc": 0.0
    },
    "field": {
     "n": 94,
     "acc": 0.02127659574468085
    },
    "expected_vs_actual": {
     "n": 30,
     "acc": 0.0
    },
    "predict_output": {
     "n": 4,
     "acc": 0.0
    },
    "diagnosis": {
     "n": 30,
     "acc": 0.0
    },
    "count": {
     "n": 4,
     "acc": 0.0
    },
    "graph_relationship": {
     "n": 66,
     "acc": 0.0
    },
    "chart": {
     "n": 7,
     "acc": 0.0
    },
    "table": {
     "n": 11,
     "acc": 0.0
    }
   }
  }
 }
}
```

## economics

```json
{
 "assumptions": {
  "screenshots_per_dau_per_day": 20,
  "answer_output_tokens": 350,
  "reasoner_prompt_overhead_tokens": 600,
  "extraction_output_tokens_cloud": 1200
 },
 "measured": {
  "local_source": "ppocrv6_small_onnx__ocr",
  "mean_context_tokens_approx": 152.229,
  "n": 500,
  "escalate_rate": 0.94,
  "escalate_rate_source": "router/summary.json pipelines_holdout gate escalated share"
 },
 "illustrative_escalate_rate": 0.3,
 "image_tokens_high": 1120,
 "prices": {
  "gemini38flash": {
   "input_per_mtok": 0.75,
   "output_per_mtok": 3.75,
   "standard_from_2027": {
    "input_per_mtok": 1.5,
    "output_per_mtok": 7.5
   },
   "sources": [
    "https://ai.google.dev/gemini-api/docs/pricing",
    "https://blog.google/innovation-and-ai/models-and-research/gemini-models/3-8-flash-and-3-8-flash-cyber/",
    "https://ai.google.dev/gemini-api/docs/generate-content/media-resolution"
   ],
   "checked": "2026-11-22"
  }
 },
 "tables": {
  "intro_rate_until_2026-12-31": {
   "cloud_direct_image_answer": {
    "usd_per_screenshot": 0.0026024999999999998,
    "usd_per_month_1k_dau": 1561.5,
    "usd_per_month_10k_dau": 15614.999999999998,
    "usd_per_month_100k_dau": 156150.0
   },
   "cloud_extract_then_text_answer": {
    "usd_per_screenshot": 0.008527499999999999,
    "usd_per_month_1k_dau": 5116.499999999999,
    "usd_per_month_10k_dau": 51164.99999999999,
    "usd_per_month_100k_dau": 511649.99999999994
   },
   "local_perception_then_cloud_text_answer": {
    "usd_per_screenshot": 0.0018766717500000002,
    "usd_per_month_1k_dau": 1126.00305,
    "usd_per_month_10k_dau": 11260.0305,
    "usd_per_month_100k_dau": 112600.30500000001
   },
   "local_with_gate_escalating_94%_to_cloud_image (measured gate rate)": {
    "usd_per_screenshot": 0.004323021749999999,
    "usd_per_month_1k_dau": 2593.8130499999997,
    "usd_per_month_10k_dau": 25938.130499999996,
    "usd_per_month_100k_dau": 259381.30499999996
   },
   "local_with_gate_escalating_30%_to_cloud_image (assumed rate, not measured)": {
    "usd_per_screenshot": 0.00265742175,
    "usd_per_month_1k_dau": 1594.45305,
    "usd_per_month_10k_dau": 15944.5305,
    "usd_per_month_100k_dau": 159445.305
   }
  },
  "standard_rate_from_2027": {
   "cloud_direct_image_answer": {
    "usd_per_screenshot": 0.0052049999999999996,
    "usd_per_month_1k_dau": 3123.0,
    "usd_per_month_10k_dau": 31229.999999999996,
    "usd_per_month_100k_dau": 312300.0
   },
   "cloud_extract_then_text_answer": {
    "usd_per_screenshot": 0.017054999999999997,
    "usd_per_month_1k_dau": 10232.999999999998,
    "usd_per_month_10k_dau": 102329.99999999999,
    "usd_per_month_100k_dau": 1023299.9999999999
   },
   "local_perception_then_cloud_text_answer": {
    "usd_per_screenshot": 0.0037533435000000003,
    "usd_per_month_1k_dau": 2252.0061,
    "usd_per_month_10k_dau": 22520.061,
    "usd_per_month_100k_dau": 225200.61000000002
   },
   "local_with_gate_escalating_94%_to_cloud_image (measured gate rate)": {
    "usd_per_screenshot": 0.008646043499999999,
    "usd_per_month_1k_dau": 5187.6260999999995,
    "usd_per_month_10k_dau": 51876.26099999999,
    "usd_per_month_100k_dau": 518762.6099999999
   },
   "local_with_gate_escalating_30%_to_cloud_image (assumed rate, not measured)": {
    "usd_per_screenshot": 0.0053148435,
    "usd_per_month_1k_dau": 3188.9061,
    "usd_per_month_10k_dau": 31889.061,
    "usd_per_month_100k_dau": 318890.61
   }
  }
 },
 "note": "Estimates, not bills. Local inference cash cost = 0 here; device time is in the latency tables."
}
```

## image_swap

```json
{
 "passed": false,
 "rule": "swapped text recall < 50% of true text recall for every config",
 "configs": {
  "applevision_accurate__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.1644298040870195,
   "code_cer_swapped": 0.6354023561426355,
   "text_recall_true": 0.6354660992888284,
   "text_recall_swapped": 0.1743976508782931
  },
  "applevision_accurate__variants__ocr": {
   "n_rows": 240,
   "code_cer_true": 0.23197944422536637,
   "code_cer_swapped": 0.39069726188815324,
   "text_recall_true": 0.5283765124161995,
   "text_recall_swapped": 0.41329248783023553
  },
  "applevision_accurate_corr__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.17755858203684038,
   "code_cer_swapped": 0.6360270165243832,
   "text_recall_true": 0.6338098885848661,
   "text_recall_swapped": 0.1739587624675863
  },
  "applevision_fast__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.4051710556281857,
   "code_cer_swapped": 0.7002687858816766,
   "text_recall_true": 0.48181205342855765,
   "text_recall_swapped": 0.1510315595105533
  },
  "glmocr_mlx_8bit__extract": {
   "n_rows": 24,
   "code_cer_true": 1.0,
   "code_cer_swapped": 1.0,
   "text_recall_true": 0.02517615626575852,
   "text_recall_swapped": 0.025048703024053584
  },
  "glmocr_mlx_8bit__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.17067425787412735,
   "code_cer_swapped": 0.6612164530602926,
   "text_recall_true": 0.6943734522264395,
   "text_recall_swapped": 0.1936819629208442
  },
  "granitedocling_mlx__extract": {
   "n_rows": 3,
   "code_cer_true": null,
   "code_cer_swapped": null,
   "text_recall_true": null,
   "text_recall_swapped": null
  },
  "granitedocling_mlx__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.5702254629985335,
   "code_cer_swapped": 0.7569976012870502,
   "text_recall_true": 0.45533730452432897,
   "text_recall_swapped": 0.20171384574791965
  },
  "indra_ocr_cpu__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.11576334886685237,
   "code_cer_swapped": 0.6261116234450699,
   "text_recall_true": 0.6556129072167295,
   "text_recall_swapped": 0.19307037847111694
  },
  "indra_ocr_cpu__variants__ocr": {
   "n_rows": 240,
   "code_cer_true": 0.16229380763593848,
   "code_cer_swapped": 0.3423265461940348,
   "text_recall_true": 0.5796052023730632,
   "text_recall_swapped": 0.46431459149183374
  },
  "lfm25vl16b_mlx_4bit__extract": {
   "n_rows": 120,
   "code_cer_true": 0.8704536146276559,
   "code_cer_swapped": 0.9141974153618416,
   "text_recall_true": 0.023631114613680764,
   "text_recall_swapped": 0.020785905276511654
  },
  "lfm25vl16b_mlx_4bit__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.40752978433591336,
   "code_cer_swapped": 0.6906175400723797,
   "text_recall_true": 0.485658296242197,
   "text_recall_swapped": 0.15481857864122914
  },
  "lfm2vl450m_mlx_4bit__extract": {
   "n_rows": 24,
   "code_cer_true": 1.0,
   "code_cer_swapped": 1.0,
   "text_recall_true": 0.018711797947180257,
   "text_recall_swapped": 0.004459308807134894
  },
  "lfm2vl450m_mlx_4bit__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.7813760828138481,
   "code_cer_swapped": 0.812103149591672,
   "text_recall_true": 0.15086716543055878,
   "text_recall_swapped": 0.03554276038591715
  },
  "lightonocr3_08b_mlx_bf16__extract": {
   "n_rows": 3,
   "code_cer_true": null,
   "code_cer_swapped": null,
   "text_recall_true": null,
   "text_recall_swapped": null
  },
  "lightonocr3_08b_mlx_bf16__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.0936528163356611,
   "code_cer_swapped": 0.6137044472579607,
   "text_recall_true": 0.6584372668869595,
   "text_recall_swapped": 0.21581791601287656
  },
  "mineru25pro_mlx_bf16__extract": {
   "n_rows": 3,
   "code_cer_true": null,
   "code_cer_swapped": null,
   "text_recall_true": null,
   "text_recall_swapped": null
  },
  "mineru25pro_mlx_bf16__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.6562756661911314,
   "code_cer_swapped": 0.8311688948360346,
   "text_recall_true": 0.3270608173633995,
   "text_recall_swapped": 0.07718403762538073
  },
  "mirage_dense__native": {
   "n_rows": 120,
   "code_cer_true": 0.3134152944381764,
   "code_cer_swapped": 0.6841054864648682,
   "text_recall_true": 0.4956574238623446,
   "text_recall_swapped": 0.11911947789310576
  },
  "mirage_dense_c01__native": {
   "n_rows": 500,
   "code_cer_true": 0.3093024243884034,
   "code_cer_swapped": 0.6788910286499653,
   "text_recall_true": 0.5203320626333493,
   "text_recall_swapped": 0.16069695259301706
  },
  "mirage_dense_c01_tiles__native": {
   "n_rows": 120,
   "code_cer_true": 0.40124975225194787,
   "code_cer_swapped": 0.6913969711913902,
   "text_recall_true": 0.4994471591105813,
   "text_recall_swapped": 0.14510515560167897
  },
  "mirage_dense_tiles__native": {
   "n_rows": 120,
   "code_cer_true": 0.3269032873087276,
   "code_cer_swapped": 0.6739940352572475,
   "text_recall_true": 0.5072793617624912,
   "text_recall_swapped": 0.1458023193189871
  },
  "mirage_sdk__native": {
   "n_rows": 120,
   "code_cer_true": 0.7297283199749088,
   "code_cer_swapped": 0.8082330039075967,
   "text_recall_true": 0.2645486647982398,
   "text_recall_swapped": 0.06575356662827483
  },
  "mirage_sdk_tiles__native": {
   "n_rows": 120,
   "code_cer_true": 0.4680080101612522,
   "code_cer_swapped": 0.7151784573025576,
   "text_recall_true": 0.46012504968049434,
   "text_recall_swapped": 0.12300868486909096
  },
  "ovisocr2_mlx_bf16__extract": {
   "n_rows": 3,
   "code_cer_true": null,
   "code_cer_swapped": null,
   "text_recall_true": null,
   "text_recall_swapped": null
  },
  "ovisocr2_mlx_bf16__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.1871898803290386,
   "code_cer_swapped": 0.6709198325914809,
   "text_recall_true": 0.7343770706714737,
   "text_recall_swapped": 0.21764411837852235
  },
  "paddleocrvl16_mlx_4bit__extract": {
   "n_rows": 3,
   "code_cer_true": null,
   "code_cer_swapped": null,
   "text_recall_true": null,
   "text_recall_swapped": null
  },
  "paddleocrvl16_mlx_4bit__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.422368379659361,
   "code_cer_swapped": 0.7267463728809531,
   "text_recall_true": 0.4961788119403271,
   "text_recall_swapped": 0.12791391724002055
  },
  "ppocrv5_mobile_onnx__ocr": {
   "n_rows": 120,
   "code_cer_true": 0.15710622007606234,
   "code_cer_swapped": 0.6483836220345055,
   "text_recall_true": 0.6699674718504287,
   "text_recall_swapped": 0.16884301546912595
  },
  "ppocrv6_medium_onnx__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.10402652945438391,
   "code_cer_swapped": 0.6229186662664407,
   "text_recall_true": 0.7610280961057699,
   "text_recall_swapped": 0.2123745306665938
  },
  "ppocrv6_small_onnx__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.10358968365505292,
   "code_cer_swapped": 0.6211431937765016,
   "text_recall_true": 0.7427134022041867,
   "text_recall_swapped": 0.20713776308277773
  },
  "ppocrv6_small_onnx__variants__ocr": {
   "n_rows": 240,
   "code_cer_true": 0.1428729286130013,
   "code_cer_swapped": 0.335425602964712,
   "text_recall_true": 0.6702489805404939,
   "text_recall_swapped": 0.5353773988461595
  },
  "ppocrv6_tiny_onnx__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.11852066998584943,
   "code_cer_swapped": 0.6221859325393543,
   "text_recall_true": 0.7225248511853392,
   "text_recall_swapped": 0.19965364515804923
  },
  "ppocrv6_tiny_onnx__variants__ocr": {
   "n_rows": 240,
   "code_cer_true": 0.19916772178736772,
   "code_cer_swapped": 0.36809132281982865,
   "text_recall_true": 0.6378330445615842,
   "text_recall_swapped": 0.5026433963389151
  },
  "qwen35_08b_mlx_4bit__extract": {
   "n_rows": 120,
   "code_cer_true": 0.578881546924203,
   "code_cer_swapped": 0.870715500294636,
   "text_recall_true": 0.049214319658583965,
   "text_recall_swapped": 0.030601404966505718
  },
  "qwen35_08b_mlx_4bit__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.4018612615639848,
   "code_cer_swapped": 0.729360712089236,
   "text_recall_true": 0.6158967309397215,
   "text_recall_swapped": 0.17034491728109685
  },
  "qwen35_2b_mlx_4bit__extract": {
   "n_rows": 120,
   "code_cer_true": 0.42425154970502316,
   "code_cer_swapped": 0.8305395639368998,
   "text_recall_true": 0.07955228367875909,
   "text_recall_swapped": 0.04005225733576474
  },
  "qwen35_2b_mlx_4bit__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.3120334447751279,
   "code_cer_swapped": 0.689741657244357,
   "text_recall_true": 0.6795125506733289,
   "text_recall_swapped": 0.18250527373072714
  },
  "qwen35_4b_mlx_4bit__extract": {
   "n_rows": 120,
   "code_cer_true": 0.13429528284858697,
   "code_cer_swapped": 0.7577859198400342,
   "text_recall_true": 0.10854043779158011,
   "text_recall_swapped": 0.04940483727282351
  },
  "qwen35_4b_mlx_4bit__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.211156601437535,
   "code_cer_swapped": 0.6856964954116908,
   "text_recall_true": 0.6785908253335581,
   "text_recall_swapped": 0.17958772673218246
  },
  "smolvlm2_256m_mlx__transcribe": {
   "n_rows": 2,
   "code_cer_true": null,
   "code_cer_swapped": null,
   "text_recall_true": null,
   "text_recall_swapped": null
  },
  "tesseract_psm11__ocr": {
   "n_rows": 500,
   "code_cer_true": 0.38703982501384326,
   "code_cer_swapped": 0.6689337793780783,
   "text_recall_true": 0.5933999317509148,
   "text_recall_swapped": 0.18308848049552498
  },
  "tesseract_psm3__ocr": {
   "n_rows": 120,
   "code_cer_true": 0.5326012720833255,
   "code_cer_swapped": 0.7437570725580283,
   "text_recall_true": 0.4153075213837352,
   "text_recall_swapped": 0.10729469176256769
  },
  "tesseract_psm6__ocr": {
   "n_rows": 120,
   "code_cer_true": 0.7257429870736151,
   "code_cer_swapped": 0.7698588179068097,
   "text_recall_true": 0.2856119841728618,
   "text_recall_swapped": 0.048973834853043956
  },
  "xiaomi_ocr0_mlx_bf16__extract": {
   "n_rows": 3,
   "code_cer_true": null,
   "code_cer_swapped": null,
   "text_recall_true": null,
   "text_recall_swapped": null
  },
  "xiaomi_ocr0_mlx_bf16__transcribe": {
   "n_rows": 120,
   "code_cer_true": 0.21050981060869012,
   "code_cer_swapped": 0.6619741593720208,
   "text_recall_true": 0.5470800069331339,
   "text_recall_swapped": 0.1285380865256221
  }
 }
}
```

## Model status

| Config | Model | Status | Commercial | Notes |
|---|---|---|---|---|
| `mirage_sdk` | Cactus Mirage | screened | True |  |
| `mirage_sdk_tiles` | Cactus Mirage | screened | True |  |
| `mirage_dense` | Cactus Mirage | screened | True |  |
| `mirage_dense_c01` | Cactus Mirage | holdout_400 | True |  |
| `mirage_dense_tiles` | Cactus Mirage | screened | True |  |
| `mirage_dense_c01_tiles` | Cactus Mirage | screened | True |  |
| `applevision_accurate` | Apple Vision OCR | holdout_400 | True |  |
| `applevision_fast` | Apple Vision OCR | holdout_400 | True |  |
| `applevision_accurate_corr` | Apple Vision OCR | holdout_400 | True |  |
| `ppocrv6_tiny_onnx` | PP-OCRv6 Tiny | holdout_400 | True |  |
| `ppocrv6_small_onnx` | PP-OCRv6 Small | holdout_400 | True |  |
| `ppocrv6_medium_onnx` | PP-OCRv6 Medium | holdout_400 | True |  |
| `ppocrv5_mobile_onnx` | PP-OCRv5 Mobile | screened | True |  |
| `indra_ocr_cpu` | Indra OCR | holdout_400 | conditional |  |
| `tesseract_psm3` | Tesseract 5 | screened | True |  |
| `tesseract_psm6` | Tesseract 5 | screened | True |  |
| `tesseract_psm11` | Tesseract 5 | holdout_400 | True |  |
| `windows_ocr` | Windows native OCR (Windows.Media.Ocr) | not_runnable_here | True | Windows-only WinRT API; not runnable or emulated on macOS. Requires physical Windows validation. |
| `xiaomi_ocr0_mlx_bf16` | Xiaomi-OCR-0 (0.8B) | screened | True |  |
| `glmocr_mlx_8bit` | GLM-OCR (0.9B) | screened | True | smoke JSON valid 6/24 < 50% |
| `glmocr_mlx_4bit` | GLM-OCR (0.9B) | skipped | True |  |
| `glmocr_mlx_bf16` | GLM-OCR (0.9B) | skipped | True |  |
| `minicpmocr_gguf_q8` | MiniCPM-OCR 1.0 (1.3B) | skipped | True |  |
| `minicpmocr_gguf_q4` | MiniCPM-OCR 1.0 (1.3B) | skipped | True |  |
| `minicpm_jev_mlx_bf16` | MiniCPM-OCR Jev (quality gate) | evaluated_as_gate | True |  |
| `paddleocrvl16_mlx_4bit` | PaddleOCR-VL 1.6 (0.9B) | screened | True |  |
| `paddleocrvl16_mlx_5bit` | PaddleOCR-VL 1.6 (0.9B) | skipped | True |  |
| `lightonocr3_08b_mlx_bf16` | LightOnOCR-3 0.8B | holdout_400 | True |  |
| `hunyuanocr_mlx_bf16` | HunyuanOCR (1B) | skipped | restricted |  |
| `deepseekocr2_mlx_4bit` | DeepSeek-OCR-2 (3.4B) | skipped | True | FileNotFoundError: [Errno 2] No such file or directory: '<lab>/runs/main/raw/deepseekocr2_mlx_4bit__tra |
| `deepseekocr2_mlx_8bit` | DeepSeek-OCR-2 (3.4B) | skipped | True |  |
| `granitedocling_mlx` | Granite Docling 258M | screened | True |  |
| `dolphin_hf_mps` | ByteDance Dolphin (0.4B) | skipped | True |  |
| `teleocr_mlx_bf16` | TeleOCR (1.2B, secondary) | error | True | FileNotFoundError: [Errno 2] No such file or directory: '<lab>/runs/main/raw/teleocr_mlx_bf16__transcri |
| `teleocr_hf_mps` | TeleOCR (1.2B, secondary) | skipped | True |  |
| `ovisocr2_mlx_bf16` | OvisOCR2 (0.8B, secondary) | screened | True |  |
| `mineru25pro_mlx_bf16` | MinerU2.5-Pro (1.2B, secondary) | screened | True |  |
| `qwen35_08b_mlx_4bit` | Qwen3.5-0.8B | screened | True | ValueError: '<data>/hf_cache/hub/models--mlx-community--Qwen3.5-0.8B-4bit/snapshots/da28692b5f139cb0ec58a356b437486b7da |
| `qwen35_08b_mlx_8bit` | Qwen3.5-0.8B | skipped | True |  |
| `qwen35_08b_mlx_bf16` | Qwen3.5-0.8B | skipped | True |  |
| `qwen35_2b_mlx_4bit` | Qwen3.5-2B | screened | True |  |
| `qwen35_2b_mlx_8bit` | Qwen3.5-2B | skipped | True |  |
| `qwen35_2b_mlx_bf16` | Qwen3.5-2B | skipped | True |  |
| `qwen35_4b_mlx_4bit` | Qwen3.5-4B | screened | True |  |
| `lfm2vl450m_mlx_4bit` | LFM2-VL-450M | screened_partial | conditional | smoke JSON valid 11/24 < 50% |
| `lfm25vl16b_mlx_4bit` | LFM2.5-VL-1.6B | screened | conditional |  |
| `lfm25vl16b_gguf_q8` | LFM2.5-VL-1.6B | skipped | conditional |  |
| `smolvlm2_256m_mlx` | SmolVLM2-256M-Video-Instruct | skipped | True |  |
| `florence2_base_hf` | Florence-2-base | skipped | True |  |
| `florence2_large_hf` | Florence-2-large | skipped | True |  |
| `moondream2_hf` | Moondream2 | skipped | True |  |
| `fastvlm_05b_mlx` | Apple FastVLM 0.5B | skipped | False |  |
| `fastvlm_15b_mlx` | Apple FastVLM 1.5B | skipped | False |  |
| `gemini38flash_api` | Gemini 3.8 Flash (cloud reference) | blocked | True |  |
