# Exhaustive search for additional competitive road tenders — result

Question: can the competitive comparison pool be taken from 8–10 independent roads to 15–20?

**Answer: no. It stays at 10, or 12 if two 2016 corridors are ever identified. The econometric search is
closed.**

Code: `code/download/scan_provias_tenders.py`. Output: `docs/provias_tender_universe.csv`.

---

## 1. Source and validation

The best available source is the SEACE/OCDS bulk release, `data/raw/seace/v3/peru_oece_{2003..2026}.jsonl.gz`.
About 2 million procurement records were scanned for buyer = Provias Nacional (MTC unit 20, the buyer behind
every `/MTC/20` code in Anexo 2), road object (CUBSO 81101510 plus corridor keywords), 2002–2017.

Validation against the known answer: the scan recovers **9 of the 10** Anexo 2 competitive roads and
**49 of the 53** colluded roads. Recall is roughly 92%, so the scan is trustworthy.

Yield: 6,932 Provias road records, of which **210 are Licitación Pública**; 158 carry a parseable MTC code;
89 of those are already in Anexo 2; **69 are not**.

## 2. Why the strict pool cannot grow

Anexo 2 lists 17 competitive road processes and 10 were geocoded. The other seven:

| process | what it is | verdict |
|---|---|---|
| `LP.18-2009` | OCR variant of `LP-18-2009` | duplicate, not a road |
| `LP-18-2009` | pasos a desnivel, Autopista Ramiro Prialé | Lima interchange, excluded by prior decision |
| `LP-16-2010` | paso a desnivel, intersección vial | Lima interchange, excluded |
| `LP-3-2010` | mantenimiento Autopista Ramiro Prialé | Lima, excluded |
| `LP-11-2013` | Av. Néstor Gambetta, Callao (VR 828M) | urban avenue, **and won by Andrade Gutiérrez + Queiroz Galvão** — using it as a competitive control would be perverse |
| `LP-14-2016` | genuinely competitive: 13 firms, 13 competitive bid rows, 0 collusive, winner E. Reyna, VR 291M | **corridor unidentified** |
| `LP-4-2016` | winner Constructora Málaga / Johesa / San Martín, VR 457M | **no obra description at all** |

The two 2016 tenders are the only real losses. They cannot be resolved: SEACE's 2016 release is broken
(36 Provias road records against 221 in 2015 and 189 in 2017), and every Provias portal
(`gis.proviasnac.gob.pe`, `gis.pvn.gob.pe`, `pvn.gob.pe`) times out from here, consistent with the earlier
finding that MTC/PROVIAS servers are geo-blocked while geocatmin is not.

## 3. Why the broad pool is not a defensible control group

The scan does find **22 genuine road-corridor Licitación Pública tenders ≥ 8M PEN, 2004–2014, that are not in
Anexo 2** (the other eight of the 30 candidates are modular-bridge purchases, asphalt emulsions and bridge
assemblies, which are not corridor works). Examples: Ayacucho–Abancay (249M, 2007), Panamericana Norte
maintenance (120M/98M/89M, 2011), vía de evitamiento Chimbote (113M, 2012), Trujillo (81M, 2006),
Paucartambo (70M, 2004), Tarapoto–Juanjuí (53M, 2005).

Three facts make them unusable as competitive controls.

1. **Anexo 2 covers only 54% of the eligible universe**, and unevenly: 17% of 2004 tenders, 44% of 2006,
   89% of 2010, 25% of 2013. Absence from Anexo 2 means Indecopi did not investigate the tender. It does not
   mean the tender was competitive.

2. **SEACE cannot fill the gap.** For road works the OCDS records carry no awards and no tenderers — every
   candidate probed has `awards=0` and a single party, the buyer. Only 14 of 82 candidates have any buena
   pro document attached. Bidder composition, the thing Indecopi actually used to classify, is unavailable.

3. **Their status is simply unknown.** Nothing in the available data says whether these 22 tenders were
   competitive or colluded, and Indecopi's selection of processes to investigate was not random, so the
   composition of Anexo 2 carries no information about the composition outside it. Unknown status is enough
   to disqualify them as controls: any colluded road admitted to the comparison group contaminates it and
   attenuates the estimate, and there is no way here to tell that attenuation from a genuinely small effect.

## 4. Consequence

The structural constraint is confirmed and it is not removable with available data: the identified
competitive comparison pool is 10 roads. No-replacement inference, HonestDiD precision, close-group support
and LOO sensitivity are all bounded by that number, and they will stay bounded.

The one remaining use for the 22-road broad pool is as a contamination bound rather than a control group:
re-estimating with it would show how fast the effect decays as controls are diluted with probably-colluded
roads. That is a weak exercise and it is not recommended as a headline.
