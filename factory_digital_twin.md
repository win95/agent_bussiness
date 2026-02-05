factory_digital_twin_agent/
├─ config/
│  ├─ app.yaml
│  ├─ model.yaml
│  ├─ ocr.yaml
│  ├─ ingestion.yaml
│  ├─ ontology.yaml
│  ├─ iot.yaml
│  ├─ policies.yaml
│  └─ logging.yaml
│
├─ data/
│  ├─ raw_docs/                 # PDF scan, ảnh, manual/catalog gốc
│  ├─ ocr_outputs/              # output OCR + layout (json/markdown)
│  ├─ normalized_docs/          # text + cấu trúc chuẩn hoá
│  ├─ extractions/              # spec/procedure/fault/entities
│  ├─ graph/                    # meta layer snapshot (KG export)
│  ├─ timeseries/               # sample telemetry exports
│  ├─ vectordb/                 # index RAG
│  └─ cache/
│
├─ src/
│  ├─ core/
│  │  ├─ agent.py               # loop think→tool→observe→decide
│  │  ├─ runtime.py             # sessions, retries, timeouts
│  │  ├─ state.py               # state machine + checkpoints
│  │  ├─ tool_registry.py
│  │  └─ model_factory.py
│  │
│  ├─ docs_ai/
│  │  ├─ ocr/
│  │  │  ├─ deepseek_ocr2.py
│  │  │  ├─ fallback_ocr.py
│  │  │  └─ layout_postprocess.py
│  │  ├─ parsing/
│  │  │  ├─ toc_detector.py
│  │  │  ├─ table_parser.py
│  │  │  ├─ figure_caption.py
│  │  │  └─ page_anchors.py
│  │  ├─ normalization/
│  │  │  ├─ language_detect.py
│  │  │  ├─ unit_normalizer.py
│  │  │  ├─ part_number_normalizer.py
│  │  │  └─ glossary_manager.py
│  │  └─ provenance/
│  │     ├─ citations.py        # page/section/figure trace
│  │     └─ doc_registry.py     # doc_id, version, checksum
│  │
│  ├─ ontology/
│  │  ├─ schemas/
│  │  │  ├─ asset_schema.json
│  │  │  ├─ spec_schema.json
│  │  │  ├─ procedure_schema.json
│  │  │  └─ alarm_fault_schema.json
│  │  ├─ taxonomy.py            # Plant→Area→Line→System→Equipment...
│  │  ├─ ids.py                 # asset_id rules + naming convention
│  │  └─ mappings/
│  │     ├─ manufacturer_map.yaml
│  │     └─ synonyms_multilang.yaml
│  │
│  ├─ extraction/
│  │  ├─ spec_extractor.py       # spec + ranges + units
│  │  ├─ procedure_extractor.py  # steps + tools + PPE + torque
│  │  ├─ bom_part_extractor.py   # parts list + compatibility
│  │  ├─ alarm_fault_extractor.py# codes + symptoms + actions
│  │  ├─ validators.py           # unit checks, regex, consistency
│  │  └─ export/
│  │     ├─ to_graph.py          # push to KG
│  │     ├─ to_rag.py            # chunk + metadata
│  │     └─ to_cmms.py           # optional (EAM/CMMS integration)
│  │
│  ├─ knowledge/
│  │  ├─ graph_store.py          # Neo4j/Janus/Arango (pluggable)
│  │  ├─ graph_queries.py        # canonical queries
│  │  ├─ rules/
│  │  │  ├─ spec_guardrails.py   # safe operating envelopes
│  │  │  └─ alarm_playbooks.py   # alarm→checks→procedure
│  │  └─ rag/
│  │     ├─ chunking.py
│  │     ├─ index_builder.py
│  │     ├─ retriever.py
│  │     └─ answer_with_citations.py
│  │
│  ├─ iot/
│  │  ├─ connectors/
│  │  │  ├─ opcua_connector.py
│  │  │  ├─ mqtt_connector.py
│  │  │  ├─ pi_historian_connector.py
│  │  │  └─ scada_connector.py
│  │  ├─ tag_model.py            # tag schema, units, sampling, ownership
│  │  ├─ binding/
│  │  │  ├─ tag_asset_linker.py  # tag ↔ asset ↔ spec
│  │  │  ├─ calibration_meta.py
│  │  │  └─ binding_quality.py
│  │  ├─ events/
│  │  │  ├─ alarm_ingest.py
│  │  │  ├─ anomaly_detection.py
│  │  │  └─ event_router.py
│  │  └─ twin_state/
│  │     ├─ digital_twin_state.py# current state per asset
│  │     └─ state_sync.py
│  │
│  ├─ workflows/
│  │  ├─ playbooks/
│  │  │  ├─ triage_alarm.yaml
│  │  │  ├─ maintenance_assistant.yaml
│  │  │  ├─ spare_parts_lookup.yaml
│  │  │  └─ change_control.yaml
│  │  ├─ planner.py
│  │  ├─ executor.py
│  │  └─ validators.py
│  │
│  ├─ guardrails/
│  │  ├─ prompt_injection.py
│  │  ├─ grounding.py
│  │  ├─ pii_redaction.py
│  │  └─ policy_engine.py
│  │
│  ├─ observability/
│  │  ├─ tracing.py
│  │  ├─ metrics.py
│  │  ├─ audit_log.py
│  │  └─ cost_tracker.py
│  │
│  └─ api/
│     ├─ server.py
│     ├─ routes/
│     │  ├─ docs.py             # upload/ingest/ocr status
│     │  ├─ meta_layer.py       # asset/spec/procedure queries
│     │  ├─ iot_binding.py      # tags, binding quality, mappings
│     │  ├─ twin.py             # twin state + events
│     │  └─ copilot.py          # Q&A + playbooks
│     └─ schemas.py
│
├─ tests/
│  ├─ unit/
│  ├─ integration/
│  ├─ eval/
│  │  ├─ datasets/
│  │  ├─ harness.py
│  │  └─ rubrics.yaml           # table fidelity, part integrity, cite accuracy
│  └─ safety/
│     ├─ injection_cases.yaml
│     └─ pii_cases.yaml
│
├─ docs/
│  ├─ README.md
│  ├─ ARCHITECTURE.md
│  ├─ ONTOLOGY.md               # meta layer schema, ID rules
│  ├─ IOT_BINDING.md            # tag conventions + mapping process
│  ├─ RUNBOOK.md
│  └─ EVALS.md
│
├─ scripts/
│  ├─ ingest_docs.py            # raw_docs → ocr_outputs → normalized_docs
│  ├─ extract_meta.py           # normalized_docs → extractions → graph
│  ├─ build_rag_index.py
│  ├─ bind_iot_tags.py
│  ├─ run_playbook.py
│  └─ run_evals.py
│
├─ deployments/
│  ├─ docker/
│  └─ k8s/
│
└─ requirements.txt
