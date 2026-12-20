# Training & evaluation

## How the classifier learns

Multinomial Naive Bayes over word unigrams + bigrams of each intent's
`examples`, with Laplace smoothing (`alpha=1.0`). `keywords` add extra token
weight and a phrase-match boost at prediction time. Confidences are a
softmax over log-scores, so they sum to 1 across intents.

## Writing good examples

- 5–10 varied examples per intent; include the phrasings users really type.
- Keep examples short and intent-pure (one intent per example).
- Add distinctive `keywords` for phrases that must win (`"opening hours"`).
- Avoid overlapping vocabulary between intents where possible.

## Measuring quality

```bash
python3 -m chatbot_platform evaluate
# Training accuracy: 98.9% (90/91)
# Hold-out accuracy: 77.3% (17/22)
```

```python
api.evaluate()            # on all training examples
api.holdout_evaluation()  # seeded 75/25 split, retrained on the 75%
api.dataset_report()      # counts + validation errors per intent
```

`training.evaluate` also returns per-intent accuracy and a confusion map
(`expected -> {predicted: count}`) to find which intents get mixed up.

## Validating a dataset

`validation.validate_dataset` flags duplicate intent names, missing/empty
examples, missing responses, and names that are not
`lowercase_with_underscores`. Run it in CI via
`python3 -m chatbot_platform validate` (non-zero exit when invalid).
