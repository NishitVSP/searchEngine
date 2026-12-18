## Navigational experiment E1: MS MARCO documents

Selection rule (fixed in advance): best ORCAS dev MRR@10 with TREC DL 2019 nDCG@10 within 0.01 of the base.

| Config | Variant | B/page | DL19 nDCG@10 | DL20 nDCG@10 | Dev MRR@100 | ORCAS dev hit@1 / MRR@10 | ORCAS test hit@1 / MRR@10 | ms/query dev / ORCAS |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| anchornav | h2-concat | 752 | 0.529 | 0.547 | 0.255 | 0.199 / 0.261 | 0.205 / 0.265 | 1.1 / 0.6 |
| anchornav | h2 | 752 | 0.529 | 0.547 | 0.255 | 0.202 / 0.263 | 0.206 / 0.265 | 1.1 / 0.6 |
| anchornav | h2t1-concat | 752 | 0.457 | 0.511 | 0.206 | 0.285 / 0.354 | 0.305 / 0.371 | 1.2 / 0.6 |
| anchornav | h2t1 | 752 | 0.457 | 0.511 | 0.206 | 0.289 / 0.356 | 0.307 / 0.371 | 1.2 / 0.6 |
| anchornav | h3-concat | 752 | 0.529 | 0.547 | 0.255 | 0.199 / 0.262 | 0.205 / 0.265 | 1.1 / 0.6 |
| anchornav | h3 | 752 | 0.529 | 0.547 | 0.255 | 0.202 / 0.263 | 0.207 / 0.265 | 1.1 / 0.6 |
| anchornav | off | 752 | 0.529 | 0.547 | 0.255 | 0.186 / 0.248 | 0.191 / 0.252 | 1.1 / 0.6 |
| anchornav10 | h2-concat | 753 | 0.528 | 0.530 | 0.245 | 0.215 / 0.283 | 0.222 / 0.285 | 1.5 / 0.7 |
| anchornav10 | h2 | 753 | 0.528 | 0.530 | 0.245 | 0.215 / 0.283 | 0.223 / 0.285 | 1.4 / 0.7 |
| anchornav10 | h2t1-concat | 753 | 0.449 | 0.495 | 0.200 | 0.294 / 0.367 | 0.314 / 0.384 | 1.5 / 0.7 |
| anchornav10 | h2t1 | 753 | 0.449 | 0.495 | 0.200 | 0.297 / 0.368 | 0.315 / 0.384 | 1.5 / 0.7 |
| anchornav10 | h3-concat | 753 | 0.528 | 0.530 | 0.245 | 0.215 / 0.283 | 0.222 / 0.285 | 1.4 / 0.7 |
| anchornav10 | h3 **selected** | 753 | 0.528 | 0.530 | 0.245 | 0.216 / 0.283 | 0.223 / 0.286 | 1.4 / 0.7 |
| anchornav10 | off | 753 | 0.528 | 0.530 | 0.245 | 0.199 / 0.268 | 0.207 / 0.271 | 1.4 / 0.7 |
| nav | h1 | 739 | 0.525 | 0.533 | 0.249 | 0.094 / 0.127 | 0.094 / 0.124 | 1.1 / 0.6 |
| nav | h2-concat | 739 | 0.525 | 0.533 | 0.249 | 0.097 / 0.131 | 0.099 / 0.129 | 1.1 / 0.6 |
| nav | h2 | 739 | 0.525 | 0.533 | 0.249 | 0.097 / 0.130 | 0.098 / 0.128 | 1.1 / 0.6 |
| nav | h2s1 | 739 | 0.525 | 0.533 | 0.249 | 0.097 / 0.130 | 0.098 / 0.128 | 1.1 / 0.6 |
| nav | h2t1-concat | 739 | 0.478 | 0.507 | 0.216 | 0.222 / 0.265 | 0.230 / 0.275 | 1.3 / 0.6 |
| nav | h2t1 | 739 | 0.478 | 0.507 | 0.215 | 0.223 / 0.266 | 0.233 / 0.277 | 1.3 / 0.6 |
| nav | h3 | 739 | 0.525 | 0.533 | 0.249 | 0.097 / 0.130 | 0.099 / 0.129 | 1.1 / 0.6 |
| nav | off | 739 | 0.525 | 0.533 | 0.249 | 0.073 / 0.106 | 0.070 / 0.102 | 1.1 / 0.6 |
| nav | t1-concat | 739 | 0.478 | 0.507 | 0.216 | 0.217 / 0.262 | 0.227 / 0.272 | 1.3 / 0.6 |
| nav | t1 | 739 | 0.478 | 0.507 | 0.215 | 0.208 / 0.250 | 0.213 / 0.257 | 1.3 / 0.6 |
## ORCAS navigational queries by class (orcas-dev, 5000 queries)

| Class | queries | share |
|---|---:|---:|
| exact | 168 | 3.4% |
| name+words | 1849 | 37.0% |
| other | 2983 | 59.7% |

hit@1 / MRR@10 per class, and over all queries:

| Config | Variant | exact | name+words | other | all |
|---|---|---:|---:|---:|---:|
| anchornav | h2-concat | 0.905 / 0.937 | 0.243 / 0.325 | 0.130 / 0.182 | 0.198 / 0.260 |
| anchornav | h2 | 0.911 / 0.941 | 0.246 / 0.328 | 0.133 / 0.183 | 0.201 / 0.262 |
| anchornav | h2t1-concat | 0.917 / 0.943 | 0.526 / 0.616 | 0.098 / 0.157 | 0.284 / 0.353 |
| anchornav | h2t1 | 0.905 / 0.936 | 0.539 / 0.624 | 0.096 / 0.155 | 0.287 / 0.355 |
| anchornav | h3-concat | 0.917 / 0.944 | 0.243 / 0.325 | 0.130 / 0.182 | 0.198 / 0.261 |
| anchornav | h3 | 0.917 / 0.944 | 0.246 / 0.328 | 0.133 / 0.183 | 0.201 / 0.262 |
| anchornav | off | 0.500 / 0.585 | 0.241 / 0.323 | 0.131 / 0.181 | 0.184 / 0.247 |
| anchornav10 | h2-concat | 0.893 / 0.933 | 0.256 / 0.339 | 0.147 / 0.206 | 0.212 / 0.280 |
| anchornav10 | h2 | 0.899 / 0.937 | 0.259 / 0.341 | 0.146 / 0.205 | 0.213 / 0.280 |
| anchornav10 | h2t1-concat | 0.911 / 0.940 | 0.530 / 0.621 | 0.110 / 0.177 | 0.292 / 0.367 |
| anchornav10 | h2t1 | 0.893 / 0.930 | 0.543 / 0.630 | 0.107 / 0.173 | 0.295 / 0.367 |
| anchornav10 | h3-concat | 0.911 / 0.942 | 0.256 / 0.339 | 0.147 / 0.206 | 0.213 / 0.280 |
| anchornav10 | h3 | 0.911 / 0.942 | 0.259 / 0.341 | 0.146 / 0.205 | 0.214 / 0.281 |
| anchornav10 | off | 0.500 / 0.584 | 0.253 / 0.336 | 0.144 / 0.204 | 0.196 / 0.265 |
| nav | h1 | 0.827 / 0.855 | 0.128 / 0.180 | 0.032 / 0.054 | 0.094 / 0.127 |
| nav | h2-concat | 0.917 / 0.942 | 0.128 / 0.180 | 0.033 / 0.055 | 0.098 / 0.131 |
| nav | h2 | 0.923 / 0.943 | 0.128 / 0.180 | 0.033 / 0.054 | 0.098 / 0.131 |
| nav | h2s1 | 0.929 / 0.948 | 0.128 / 0.180 | 0.033 / 0.054 | 0.098 / 0.131 |
| nav | h2t1-concat | 0.929 / 0.948 | 0.423 / 0.503 | 0.052 / 0.079 | 0.219 / 0.265 |
| nav | h2t1 | 0.893 / 0.927 | 0.432 / 0.509 | 0.051 / 0.078 | 0.220 / 0.266 |
| nav | h3 | 0.929 / 0.948 | 0.128 / 0.180 | 0.033 / 0.054 | 0.098 / 0.131 |
| nav | off | 0.298 / 0.359 | 0.120 / 0.172 | 0.030 / 0.051 | 0.072 / 0.106 |
| nav | t1-concat | 0.821 / 0.871 | 0.422 / 0.502 | 0.052 / 0.078 | 0.214 / 0.262 |
| nav | t1 | 0.482 / 0.517 | 0.427 / 0.505 | 0.051 / 0.077 | 0.204 / 0.250 |

Examples per class (query -> clicked site):

- exact: "all lifting" -> alllifting.com.au; "godan river" -> godanriver.com; "highland in" -> highland.in.gov; "montpelier indiana" -> montpelier-indiana.com; "j. d. power" -> jdpower.com; "tmz .." -> tmz.com; "ecorse" -> ecorse.education; "labels@fda" -> labels.fda.gov
- name+words: "www.powerpakce.org" -> powerpak.com; "agi io drawing" -> draw.io; "tunein kostenlos" -> tunein.com; "western peterbilt seattle" -> westernpeterbilt.com; "1800wheelchairs" -> 1800wheelchair.com; "the press democrat santa rosa ca" -> classifieds.pressdemocrat.com; "ncuone" -> ncu.edu; "dodge rams" -> dodge.com
- other: "h20 american water" -> amwater.com; "is my internet good" -> testmy.net; "blue moutnain" -> bluemountain.ca; "suivi colis chine" -> track-chinapost.com; "log cabins for sale in arkansas" -> ulrichlogcabins.com; "slare" -> slate.com; "michigan state university federal union" -> msufcu.org; "bars near me open now" -> restaurantsnearme-opennow.com
