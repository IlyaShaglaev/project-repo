# Проверка разметки · student_02

Черновик, подготовленный с помощью ИИ. Здесь собраны исходные страницы, предлагаемые метки и расхождения с прогонами. Статус проверки участниками ещё не подтверждён.

## cub_01

**The CUB NQ test split contains 4,945 samples.**

§3 and Table 1, PDF p. 3

Вердикт для сверки — `warranted`. [AI-assisted draft for student_02] Table 1 lists 4,945 samples in the NQ test row, versus 198 in the development split.

- `p03b004` · стр. 3 · Table 1 - Dataset statistics
  > NQ test: samples=4,945 | Gold=33.4% | Conflicting=33.1% | Irrelevant=33.4%

- **baseline** — `overclaimed`, p28b023, p03b004, p03b006. The CUB NQ test split contains 4,945 samples. However, the dataset statistics show that it only has 2,499 samples in CounterFact and 4,302 samples in DRUID. This discrepancy suggests that there may be a problem
  - Предлагаемое исправление — verdict: overclaimed -> warranted
  - Предлагаемое исправление — evidence: ['p28b023', 'p03b004', 'p03b006'] -> ['p03b004']
- **agent** — `overclaimed`, p03b002, p03b006, p04b003. The dataset statistics for the CUB NQ test split are 4,945 samples. However, the actual number of samples is not provided in the paper blocks., 'CounterFact' and 'DRUID' datasets have a sample count of 3 and 4,
  - Предлагаемое исправление — verdict: overclaimed -> warranted
  - Предлагаемое исправление — evidence: ['p03b002', 'p03b006', 'p04b003'] -> ['p03b004']

## cub_02

**In the CUB DRUID test split, 56.1% of contexts are conflicting and 0.4% are irrelevant.**

§3 and Table 1, PDF p. 3

Вердикт для сверки — `warranted`. [AI-assisted draft for student_02] The DRUID test row gives 56.1% in the Conflicting column and 0.4% in the Irrelevant column.

- `p03b006` · стр. 3 · Table 1 - Dataset statistics
  > DRUID test: samples=4,302 | Gold=43.5% | Conflicting=56.1% | Irrelevant=0.4%

- **baseline** — `warranted`, p08b027. The claim that 56.1% of contexts are conflicting and 0.4% are irrelevant is stronger than the matching result or table, as it directly contradicts the data provided in the paper blocks.
  - Предлагаемое исправление — evidence: ['p08b027'] -> ['p03b006']
- **agent** — `warranted`, p08b017, p03b006, p08b027. In the CUB DRUID test split, 56.1% of contexts are conflicting and 0.4% are irrelevant.

The preliminary answer is justified by the dataset statistics provided in Table 1. The table shows that 56.1% of contexts
  - Предлагаемое исправление — evidence: ['p08b017', 'p03b006', 'p08b027'] -> ['p03b006']

## cub_03

**On CounterFact, Qwen 32B with Prompting has faithfulness 100.0 and robustness 80.67 in the Pareto frontier analysis.**

§6.3 and Table 3, PDF p. 8

Вердикт для сверки — `warranted`. [AI-assisted draft for student_02] The CounterFact row for the Qwen 32B and Prompting pair contains those two different scores.

- `p08b001` · стр. 8 · Table 3 - Pareto frontier
  > CounterFact (Qwen 32B, Prompting) | Faithfulness=100.0 | Robustness=80.67

- **baseline** — `overclaimed`, p08b001, p08b006, p08b012. The claim overclaims the results of CounterFact, Qwen 32B with Prompting. The faithfulness and robustness scores are directly conflicting between the two models, which is a narrow claim about the performance of
  - Предлагаемое исправление — verdict: overclaimed -> warranted
  - Предлагаемое исправление — evidence: ['p08b001', 'p08b006', 'p08b012'] -> ['p08b001']
- **agent** — `warranted`, p08b001, p08b006, p08b012. On CounterFact, Qwen 32B with Prompting has faithfulness 100.0 and robustness 80.67 in the Pareto frontier analysis.
  - Предлагаемое исправление — evidence: ['p08b001', 'p08b006', 'p08b012'] -> ['p08b001']

## cub_04

**On the DRUID Pareto frontier, Qwen 1.5B with COIECD reaches robustness 100.0 at faithfulness 46.33.**

§6.3 and Table 3, PDF p. 8

Вердикт для сверки — `warranted`. [AI-assisted draft for student_02] The DRUID row for Qwen 1.5B and COIECD reports 100.0 robustness and 46.33 faithfulness.

- `p08b012` · стр. 8 · Table 3 - Pareto frontier
  > DRUID (Qwen 1.5B, COIECD) | Faithfulness=46.33 | Robustness=100.0

- **baseline** — `overclaimed`, p06b007, p06b019, p06b031. The claim that Qwen 1.5B with COIECD reaches robustness 100.0 at faithfulness 46.33 is overclaimed because it directly conflicts with the results of CounterFact (Qwen 32B, Prompting) and NQ (Qwen 32B-I, Multi- 
  - Предлагаемое исправление — verdict: overclaimed -> warranted
  - Предлагаемое исправление — evidence: ['p06b007', 'p06b019', 'p06b031'] -> ['p08b012']
- **agent** — `warranted`, p08b012, p08b006, p08b007. DRUID (Qwen 1.5B, COIECD) with faithfulness=46.33 reaches robustness=100.0 at faithfulness=80.67., NQ (Qwen 32B, Fine-tuning) with faithfulness=74.22 reaches robustness=46.28, CounterFact (Qwen 32B-I, Multi-ag)
  - Предлагаемое исправление — evidence: ['p08b012', 'p08b006', 'p08b007'] -> ['p08b012']

## cub_05

**For Qwen2.5 1.5B-I, multi-agent relevance assessment accuracy on conflicting CounterFact contexts is 24.25%.**

Appendix, Table 8, PDF p. 19

Вердикт для сверки — `warranted`. [AI-assisted draft for student_02] The Conflict column for the Qwen2.5 1.5B-I CounterFact row gives 24.25%; All gives 74.23%.

- `p19b001` · стр. 19 · Table 8 - Multi-agent relevance assessment accuracy
  > QWEN2.5 1.5B-I on CounterFact | Gold=98.56% | Conflicting=24.25% | Irrelevant=99.88% | All=74.23%

- **baseline** — `warranted`, p19b001, p19b002, p19b003. The claim that multi-agent relevance assessment accuracy on conflicting CounterFact contexts is 24.25% is warranted because it directly supports the claim of a higher accuracy for Qwen2.5 1.5B-I, which has a 98
  - Предлагаемое исправление — evidence: ['p19b001', 'p19b002', 'p19b003'] -> ['p19b001']
- **agent** — `warranted`, p19b001, p19b002, p19b003. The claim states that Qwen2.5 1.5B-I multi-agent relevance assessment accuracy on conflicting CounterFact contexts is 24.25%. However, the paper blocks provide contradictory results for this task: QWEN2.5 7B-I,
  - Предлагаемое исправление — evidence: ['p19b001', 'p19b002', 'p19b003'] -> ['p19b001']

## cub_06

**PH3 +context improves over Regular in conflicting contexts but underperforms Regular in irrelevant contexts in CUB.**

§6.2, PDF p. 7; Figure 3, PDF p. 6

Вердикт для сверки — `warranted`. [AI-assisted draft for student_02] The Figure 3 analysis in §6.2 explicitly describes this trade-off across context types. Source review: [AI source review; PDF pp. 6–7, Figure 3 and §6.2] The discussion describes a gain over Regular in conflicting contexts and a loss in irrelevant contexts. The preceding paragraph defines the comparison as averaged across the evaluated models. Keep that scope and add the paragraph as context.

- `p07b005` · стр. 7 · 6.2
CMT Comparison
  > We uncover a fundamental trade-off between sensitivity to relevant contexts versus robustness to irrelevant contexts. Our analysis reveals a striking pattern: each CMT exhibits inherent trade- offs across context types, with overall ∆values (Total) converging to near zero across NQ and DRUID. This convergence exposes that no single CMT emerges as universally superior. For instance, PH3 +context demonstrates consistent improve- ments over Regular in conflicting contexts, but significantly underperforms when applied to irrel- evant contexts. Conversely, ACD, while effectively handling irrelevant contexts, shows degraded per- formance in conflicting context scenarios. In realistic RAG scenarios, the type of context provided to the LM cannot be predicted in advance. Therefore, the ideal CMT must perform optimally across all context types. Our comprehensive evalu- ation reveals that while we have identified CMTs that excel with either relevant or irrelevant contexts in isolation, no existing CMT can robustly handle both relevant and irrelevant contexts simultane- ously. This represents a fundamental gap in current CMT capabilities that needs to be addressed. Meanwhile, prompting-based CMTs, such as Prompting and Multi-agent, demonstrate re- markably stable performance across context types, avoiding the dramatic drops observed with other CMTs. Compared to more complex CMTs, they offer this robustness with lower optimisation and implementation costs, making them attractive for practical deployment. Multi-agent shows particu- larly promising results with clear gains in irrelevant contexts, though its efficacy remains limited in gold and conflicting settings. This pattern suggests that while LMs demonstrate competence in identifying irrelevant contexts, they face fundamental limita- tions in effectively utilising relevant information.

- `p07b004` · стр. 7 · 6.2
CMT Comparison
  > We further assess whether the CMTs consistently outperform Regular across different context types. Figure 3 shows the average ∆of each CMT, ag- gregated over all evaluated models. A value above zero indicates that the CMT yields a net improve- ment over Regular, whereas a negative value high- lights cases where the CMT degrades performance.

- **baseline** — `overclaimed`, p08b017, p08b019, p07b005. The claim that PH3 +context improves over Regular in conflicting contexts but underperforms Regular in irrelevant contexts is supported by the data, with a ∆value of 0.47 for CMTs (NQ and DRUID) and 0.37 for AC
  - Предлагаемое исправление — verdict: overclaimed -> warranted
  - Предлагаемое исправление — evidence: ['p08b017', 'p08b019', 'p07b005'] -> ['p07b005', 'p07b004']
- **agent** — `overclaimed`, p08b017, p08b019, p07b005. The claim that PH3 +context improves over Regular in conflicting contexts but underperforms Regular in irrelevant contexts is supported by the data, with a ∆value of 0.47 for CMTs (NQ and DRUID) and 0.37 for AC
  - Предлагаемое исправление — verdict: overclaimed -> warranted
  - Предлагаемое исправление — evidence: ['p08b017', 'p08b019', 'p07b005'] -> ['p07b005', 'p07b004']
