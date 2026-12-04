# Decisions and risks

## Decision records

| Context                                  | Decision                                              | Consequence                                                 |
|:-----------------------------------------|:------------------------------------------------------|:------------------------------------------------------------|
| Unobserved preparation duration          | Use historical restaurant prep average                | Limits leakage and increases irreducible error              |
| Rare costly cancellations                | Use training OOF cost to set contact threshold        | Saves modelled cost but depends on INR assumptions          |
| Private support data                     | Omit raw content and identifiers from prediction logs | Protects privacy but limits forensic debugging              |
| Small local generation model unavailable | Copy retrieved policy after a similarity guard        | Stable output; a wrong source still produces a wrong answer |

## Risk register

| Risk                     | Control                                                   | Owner        |
|:-------------------------|:----------------------------------------------------------|:-------------|
| Drift                    | Weekly PSI and labelled performance review                | ML owner     |
| Biased interventions     | Monitor city recall and review counts                     | Operations   |
| Irrelevant policy        | Escalate unsupported questions and audit retrieval errors | Support lead |
| Unknown production costs | Trial contact policies with human oversight               | Operations   |
