# Theory map

| Topic | Artifact | Label | Status |
|---|---|---|---|
| KV cache footprint | `calculators/kv_cache.py` | theoretical | pure formula; test vector only |
| Model weight footprint | `calculators/model_size.py` | theoretical | pure formula; observed sizes not measured |
| Queue wait | `calculators/latency.py` | theoretical | M/M/1 and M/D/1 assumptions explicit |
| Cost | `calculators/cost.py` | theoretical | caller-supplied price and throughput only |
| GPU fit | `calculators/gpu_selector.py` | theoretical | necessary-but-not-sufficient fit check |
| Continuous batching | `simulators/continuous_batching.py` | simulated | uncalibrated scheduler model |
| Prefill saturation | `simulators/prefill_saturation.py` | simulated | corrected implementation only |
| Prefix caching | `simulators/prefix_caching.py` | simulated | seeded LRU model |
| Speculative decoding | `simulators/speculative_decoding_bound.py` | simulated | vLLM/B18 hypothesis; not Ollama |
| Quantization impact | `simulators/quantization_impact.py` | simulated | bandwidth-bound model only |
| Autoscaling | `simulators/autoscaling_threshold.py` | simulated | threshold model, not production measurement |

No row in this map is a measured result. Simulator values must remain in labeled
simulated sections and must not populate measured README tables.
