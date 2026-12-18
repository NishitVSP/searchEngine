## ORCAS navigational queries by class (orcas-test, 5000 queries)

| Class | queries | share |
|---|---:|---:|
| exact | 197 | 3.9% |
| name+words | 1883 | 37.7% |
| other | 2920 | 58.4% |

hit@1 / MRR@10 per class, and over all queries:

| Config | Variant | exact | name+words | other | all |
|---|---|---:|---:|---:|---:|
| anchornav | h2-concat | 0.954 / 0.963 | 0.232 / 0.315 | 0.135 / 0.186 | 0.204 / 0.265 |
| anchornav | h2 | 0.949 / 0.959 | 0.233 / 0.314 | 0.136 / 0.186 | 0.204 / 0.265 |
| anchornav | h2t1-concat | 0.954 / 0.963 | 0.541 / 0.623 | 0.108 / 0.166 | 0.304 / 0.370 |
| anchornav | h2t1 | 0.939 / 0.955 | 0.546 / 0.626 | 0.108 / 0.165 | 0.306 / 0.370 |
| anchornav | h3-concat | 0.964 / 0.969 | 0.232 / 0.315 | 0.135 / 0.186 | 0.204 / 0.265 |
| anchornav | h3 | 0.964 / 0.969 | 0.233 / 0.314 | 0.136 / 0.186 | 0.205 / 0.265 |
| anchornav | off | 0.609 / 0.684 | 0.229 / 0.311 | 0.134 / 0.184 | 0.188 / 0.251 |
| anchornav10 | h2-concat | 0.954 / 0.961 | 0.248 / 0.333 | 0.151 / 0.210 | 0.219 / 0.286 |
| anchornav10 | h2 | 0.949 / 0.958 | 0.251 / 0.334 | 0.151 / 0.210 | 0.220 / 0.286 |
| anchornav10 | h2t1-concat | 0.949 / 0.960 | 0.545 / 0.630 | 0.122 / 0.186 | 0.314 / 0.383 |
| anchornav10 | h2t1 | 0.934 / 0.951 | 0.550 / 0.632 | 0.121 / 0.184 | 0.315 / 0.383 |
| anchornav10 | h3-concat | 0.959 / 0.965 | 0.248 / 0.333 | 0.151 / 0.210 | 0.219 / 0.286 |
| anchornav10 | h3 | 0.959 / 0.965 | 0.251 / 0.334 | 0.151 / 0.210 | 0.220 / 0.286 |
| anchornav10 | off | 0.584 / 0.663 | 0.247 / 0.331 | 0.149 / 0.208 | 0.203 / 0.272 |
| nav | h1 | 0.812 / 0.836 | 0.120 / 0.167 | 0.029 / 0.049 | 0.094 / 0.125 |
| nav | h2-concat | 0.934 / 0.948 | 0.120 / 0.168 | 0.029 / 0.050 | 0.099 / 0.129 |
| nav | h2 | 0.904 / 0.925 | 0.119 / 0.167 | 0.029 / 0.049 | 0.098 / 0.128 |
| nav | h2s1 | 0.929 / 0.946 | 0.119 / 0.167 | 0.029 / 0.049 | 0.098 / 0.129 |
| nav | h2t1-concat | 0.944 / 0.956 | 0.430 / 0.505 | 0.054 / 0.078 | 0.230 / 0.273 |
| nav | h2t1 | 0.898 / 0.923 | 0.439 / 0.511 | 0.055 / 0.078 | 0.233 / 0.275 |
| nav | h3 | 0.939 / 0.952 | 0.119 / 0.167 | 0.029 / 0.049 | 0.099 / 0.129 |
| nav | off | 0.315 / 0.369 | 0.115 / 0.163 | 0.026 / 0.046 | 0.071 / 0.103 |
| nav | t1-concat | 0.858 / 0.881 | 0.430 / 0.505 | 0.054 / 0.078 | 0.227 / 0.270 |
| nav | t1 | 0.442 / 0.474 | 0.437 / 0.509 | 0.053 / 0.076 | 0.213 / 0.255 |

Examples per class (query -> clicked site):

- exact: "knott's" -> knotts.com; "bubbabrands" -> bubbabrands.com; "rino art district" -> rinoartdistrict.org; "legoshop" -> shop.lego.com; "tami flu" -> tamiflu.com; "poloniex" -> m.poloniex.com; "my all savers" -> myallsavers.com; "az procure" -> spo.az.gov
- name+words: "rover.om" -> rover.com; "gpsjackets.org" -> gpsjackets.org; "mango languages spanish" -> mangolanguages.com; "my cme.com" -> mycme.com; "genesishcc central systems" -> genesishcc.com; "amp research steps not working" -> amp-research.com; "windstream .net" -> windstream.com; "ves services login" -> vesservices.com
- other: "spain products" -> tienda.com; "bakery athens ga" -> ceciliascakes.com; "tablout" -> tableau.com; "l&t rainbow portal" -> larsentoubro.com; "merril lynch log in" -> benefits.ml.com; "www.wvboardofnursing.org" -> lpnboard.state.wv.us; "iah airport" -> flymemphis.com; "texas stautes" -> statutes.legis.state.tx.us
