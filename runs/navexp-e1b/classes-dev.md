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
