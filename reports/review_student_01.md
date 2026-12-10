# Проверка разметки · student_01

Черновик, подготовленный с помощью ИИ. Здесь собраны исходные страницы, предлагаемые метки и расхождения с прогонами. Статус проверки участниками ещё не подтверждён.

## mme_01

**MME-CoT contains 1,130 questions and 3,865 key-step annotations.**

§3 and Table 1, PDF p. 4

Вердикт для сверки — `warranted`. [AI-assisted draft for student_01] Table 1 gives both benchmark totals.

- `p04b002` · стр. 4 · Table 1 - Benchmark statistics
  > Total questions 1,130 - Reasoning questions 837 (74.1%) Multiple-choice questions 431 Free-form questions 406 - Perception questions 293 (25.9%) Multiple-choice questions 275 Free-form questions 18

- `p04b003` · стр. 4 · Table 1 - Benchmark statistics
  > Total key step annotation 3,865 - Total inference conclusions 2,667 - Average inference conclusions 3.2 - Total image captions 1,198 - Average image captions 1.4 Reference image caption item 1,579 Average reference caption 1.9

- **baseline** — `warranted`, p04b002. The claim contains a total of 1,130 questions and 3,865 key-step annotations. The paper states that MME-CoT contains 1,130 questions with 3,865 key step annotation. However, the claim is overclaimed as it only 
  - Предлагаемое исправление — evidence: ['p04b002'] -> ['p04b002', 'p04b003']
- **agent** — `warranted`, p04b002, p04b048, p04b057. The paper does not provide a clear distinction between the model-based and human-assessment approaches used in MME-CoT. The two-stage classification approach is described, but it is unclear how these different 
  - Предлагаемое исправление — evidence: ['p04b002', 'p04b048', 'p04b057'] -> ['p04b002', 'p04b003']

## mme_02

**Kimi k1.5 achieves a CoT Quality F1 score of 64.2 on MME-CoT.**

§4.2 and Table 2, PDF p. 8

Вердикт для сверки — `warranted`. [AI-assisted draft for student_01] The Kimi k1.5 row reports 64.2 in the F1 column.

- `p08b017` · стр. 8 · Table 2 - Overall results
  > Kimi k1.5 | F1 Score: 64.2 | Precision: 92.0 | Image Precision: 78.1 | Conclusion Precision: 89.8 | Recall: 49.3 | Image Recall: 62.9 | Conclusion Recall: 47.9 | Average Robustness: 1.4 | Stability: 2.9 | CoT Perception: 65.7 | Direct Perception: 62.9 | Efficacy: 0.0 | CoT Reasoning: 40.0 | Direct Reasoning: 40.0 | Average Efficiency: 82.2 | Relevance Rate: 92.2 | Image Efficiency: 82.2 | Conclusion Efficiency: 97.2 | Reflection Quality: 72.2

- **baseline** — `warranted`, p08b024, p01b054, p03b005. Kimi k1.5 achieves the highest F1 score, 64.2 on MME-CoT.
  - Предлагаемое исправление — evidence: ['p08b024', 'p01b054', 'p03b005'] -> ['p08b017']
- **agent** — `warranted`, p08b024, p01b054, p08b017. Kimi k1.5 achieves the highest F1 score, 64.2 on MME-CoT, while other models achieve lower scores. This indicates that Kimi k1.5 is a better model for reasoning quality and robustness compared to other open-源模型
  - Предлагаемое исправление — evidence: ['p08b024', 'p01b054', 'p08b017'] -> ['p08b017']

## mme_03

**QVQ-72B exceeds its base model Qwen2-VL-72B by 5.8 points in CoT Quality F1 on MME-CoT.**

§4.2, ‘Models with reflection’, and Table 2, PDF p. 8

Вердикт для сверки — `warranted`. [AI-assisted draft for student_01] The two F1 values are 56.2 for the base model and 62.0 for QVQ-72B, a 5.8-point gap. Source review: [AI source review; PDF p. 8, Table 2 and §4.2] The respective F1 values are 56.2 for Qwen2-VL-72B and 62.0 for QVQ-72B, a gain of 5.8 points. The paragraph identifies Qwen2-VL-72B as the base model, so add it as evidence.

- `p08b011` · стр. 8 · Table 2 - Overall results
  > Qwen2-VL-72B | F1 Score: 56.2 | Precision: 77.3 | Image Precision: 67.2 | Conclusion Precision: 70.3 | Recall: 44.2 | Image Recall: 57.1 | Conclusion Recall: 42.2 | Average Robustness: -2.0 | Stability: -6.3 | CoT Perception: 68.9 | Direct Perception: 75.2 | Efficacy: 2.3 | CoT Reasoning: 38.9 | Direct Reasoning: 36.6 | Average Efficiency: 96.5 | Relevance Rate: 92.9 | Image Efficiency: 86.0 | Conclusion Efficiency: 98.7 | Reflection Quality: 100

- `p08b013` · стр. 8 · Table 2 - Overall results
  > QVQ-72B | F1 Score: 62.0 | Precision: 80.2 | Image Precision: 73.9 | Conclusion Precision: 77.5 | Recall: 50.5 | Image Recall: 60.1 | Conclusion Recall: 48.9 | Average Robustness: - | Stability: - | CoT Perception: 70.0 | Direct Perception: - | Efficacy: - | CoT Reasoning: 41.0 | Direct Reasoning: - | Average Efficiency: 74.0 | Relevance Rate: 83.7 | Image Efficiency: 63.9 | Conclusion Efficiency: 95.1 | Reflection Quality: 61.7

- `p08b028` · стр. 8 · 4.2. Quantitative Results
  > Models with reflection largely benefit CoT quality. As shown in Table 2, the F1 scores of the two models with reflection capability most closely approach GPT-4o. After specifically fine-tuning for the reasoning capabilities from Qwen2-VL-72B, QVQ surpasses its base model by 5.8%. Notably, although QVQ generates longer CoT sequences than Qwen2-VL-72B, QVQ’s precision still exceeds Qwen2- VL-72B by 2.9%, indicating superior accuracy in each rea- soning step. Kimi k1.5 also surpasses the previous state-of- the-art model GPT-4o, obtaining the highest CoT quality.

- **baseline** — `warranted`, p08b011, p08b024, p07b030. The fine-grained reflection capability greatly enhances the CoT quality, e.g., QVQ achieves F1 Score of 62.0%, largely surpassing Qwen2-VL-72B by 6.8%. Kimi k1.5 beats GPT-4o and achieves the best quality. As a
  - Предлагаемое исправление — evidence: ['p08b011', 'p08b024', 'p07b030'] -> ['p08b011', 'p08b013', 'p08b028']
- **agent** — `warranted`, p23b018, p24b003, p27b013. QVQ surpasses its base model by 5.8% in CoT quality, and Qwen2-VL-72B achieves F1 Score of 62.0%, which is significantly higher than GPT-4o's 56.2%. The fine-grained reflection capability greatly enhances the F
  - Предлагаемое исправление — evidence: ['p23b018', 'p24b003', 'p27b013'] -> ['p08b011', 'p08b013', 'p08b028']

## mme_04

**InternVL2.5-8B has a stability score of -6.8 points on MME-CoT perception tasks.**

§4.2, ‘CoT impairs perception task performance’, PDF p. 9; Table 2, PDF p. 8

Вердикт для сверки — `warranted`. [AI-assisted draft for student_01] Table 2 lists -6.8 in Stability for InternVL2.5-8B. This uses the reported metric column.

- `p08b007` · стр. 8 · Table 2 - Overall results
  > InternVL2.5-8B | F1 Score: 41.1 | Precision: 60.0 | Image Precision: 52.4 | Conclusion Precision: 50.8 | Recall: 31.3 | Image Recall: 40.4 | Conclusion Recall: 30.6 | Average Robustness: -3.0 | Stability: -6.8 | CoT Perception: 56.8 | Direct Perception: 63.8 | Efficacy: 0.9 | CoT Reasoning: 30.4 | Direct Reasoning: 29.5 | Average Efficiency: 98.4 | Relevance Rate: 96.8 | Image Efficiency: 93.0 | Conclusion Efficiency: 98.9 | Reflection Quality: 100

- **baseline** — `warranted`, p06b031, p07b003, p08b007. The fine-grained reflection capability greatly enhances the CoT quality, e.g., QVQ achieves F1 Score of 62.0%, largely surpassing Qwen2-VL-72B by 6.8%. Kimi k1.5 beats GPT-4o and achieves the best quality. As a
  - Предлагаемое исправление — evidence: ['p06b031', 'p07b003', 'p08b007'] -> ['p08b007']
- **agent** — `warranted`, p03b005, p06b031, p07b003. The fine-grained reflection capability greatly enhances the CoT quality, e.g., QVQ achieves F1 Score of 62.0%, largely surpassing Qwen2-VL-72B by 6.8%. Kimi k1.5 beats GPT-4o and achieves the best quality. As a
  - Предлагаемое исправление — evidence: ['p03b005', 'p06b031', 'p07b003'] -> ['p08b007']

## mme_05

**Both QVQ-72B and Virgo-72B obtain reflection quality scores of about 60% on MME-CoT.**

§4.2, ‘Reflection often fails to help’, PDF p. 9; Table 2, PDF p. 8

Вердикт для сверки — `warranted`. [AI-assisted draft for student_01] Table 2 reports 61.7 for QVQ-72B and 60.6 for Virgo-72B, both close to 60%.

- `p08b012` · стр. 8 · Table 2 - Overall results
  > Virgo-72B | F1 Score: 60.8 | Precision: 79.5 | Image Precision: 71.6 | Conclusion Precision: 72.7 | Recall: 49.2 | Image Recall: 60.5 | Conclusion Recall: 47.7 | Average Robustness: -2.6* | Stability: -2.2* | CoT Perception: 73.7* | Direct Perception: 75.9* | Efficacy: -3.1* | CoT Reasoning: 46.4* | Direct Reasoning: 49.5* | Average Efficiency: 75.0 | Relevance Rate: 90.6 | Image Efficiency: 79.8 | Conclusion Efficiency: 95.6 | Reflection Quality: 60.6

- `p08b013` · стр. 8 · Table 2 - Overall results
  > QVQ-72B | F1 Score: 62.0 | Precision: 80.2 | Image Precision: 73.9 | Conclusion Precision: 77.5 | Recall: 50.5 | Image Recall: 60.1 | Conclusion Recall: 48.9 | Average Robustness: - | Stability: - | CoT Perception: 70.0 | Direct Perception: - | Efficacy: - | CoT Reasoning: 41.0 | Direct Reasoning: - | Average Efficiency: 74.0 | Relevance Rate: 83.7 | Image Efficiency: 63.9 | Conclusion Efficiency: 95.1 | Reflection Quality: 61.7

- **baseline** — `overclaimed`, p08b028, p08b012. The QVQ-72B model obtains reflection quality scores of about 60% on MME-CoT, while the Virgo-72B model only achieves a score of about 40%. This suggests that the QVQ-72B model may not be as effective in terms 1
  - Предлагаемое исправление — verdict: overclaimed -> warranted
  - Предлагаемое исправление — evidence: ['p08b028', 'p08b012'] -> ['p08b012', 'p08b013']
- **agent** — `warranted`, p09b026, p08b028. The QVQ-72B and Virgo-72B models obtain reflection quality scores of about 60%, indicating that approximately 40% of reflection attempts fail to contribute meaningfully to answer accuracy. Even for a closed-sou
  - Предлагаемое исправление — evidence: ['p09b026', 'p08b028'] -> ['p08b012', 'p08b013']

## mme_06

**Both the 8B and 78B versions of InternVL2.5-MPO have positive average robustness scores on MME-CoT.**

§4.2 and Table 2, PDF p. 8

Вердикт для сверки — `warranted`. [AI-assisted draft for student_01] The Average Robustness values are 0.6 and 0.2, respectively. Stability is a separate column.

- `p08b009` · стр. 8 · Table 2 - Overall results
  > InternVL2.5-8B-MPO | F1 Score: 43.0 | Precision: 60.4 | Image Precision: 60.8 | Conclusion Precision: 49.9 | Recall: 33.4 | Image Recall: 44.9 | Conclusion Recall: 31.8 | Average Robustness: 0.6 | Stability: 0.3 | CoT Perception: 62.5 | Direct Perception: 62.1 | Efficacy: 0.8 | CoT Reasoning: 30.1 | Direct Reasoning: 29.3 | Average Efficiency: 94.7 | Relevance Rate: 89.3 | Image Efficiency: 84.0 | Conclusion Efficiency: 96.4 | Reflection Quality: 100

- `p08b010` · стр. 8 · Table 2 - Overall results
  > InternVL2.5-78B-MPO | F1 Score: 52.7 | Precision: 73.6 | Image Precision: 68.4 | Conclusion Precision: 63.0 | Recall: 41.1 | Image Recall: 53.6 | Conclusion Recall: 39.1 | Average Robustness: 0.2 | Stability: -2.0 | CoT Perception: 68.3 | Direct Perception: 70.3 | Efficacy: 2.4 | CoT Reasoning: 38.0 | Direct Reasoning: 35.6 | Average Efficiency: 99.6 | Relevance Rate: 99.2 | Image Efficiency: 98.1 | Conclusion Efficiency: 98.0 | Reflection Quality: 100

- **baseline** — `warranted`, p08b026, p08b010. The two images have only one distinct peak each, which is not a suitable comparison for assessing the robustness of models in CoT. The results from InternVL2.5-8B-MPO and InternVL2.5-78B-MPO are similar but not
  - Предлагаемое исправление — evidence: ['p08b026', 'p08b010'] -> ['p08b009', 'p08b010']
- **agent** — `warranted`, p01b053, p08b026. The 8B and 78B versions of InternVL2.5-MPO have positive average robustness scores on MME-CoT, but the 16B version does not., The 8B and 78B versions of InternVL2.5-MPO have positive average robustness scores, 
  - Предлагаемое исправление — evidence: ['p01b053', 'p08b026'] -> ['p08b009', 'p08b010']
