#!/usr/bin/env python3
"""
SYNAX-Core QLoRA Fine-Tuning Pipeline (`deploy/sovereign-llm/train_lora.py`)
===========================================================================
Trains a custom LoRA adapter on a GPU server using the verified Q&A JSONL
corpus exported from `chat.synaxcode.com` (Cortex -> Download Core Corpus JSONL).

Requirements (on GPU server):
    pip install torch transformers peft trl datasets bitsandbytes accelerate

Example:
    python3 train_lora.py --corpus synax_core_corpus.jsonl \
      --base-model Qwen/Qwen2.5-7B-Instruct --output-dir ./synax-core-lora
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List


def load_corpus_records(corpus_path: Path) -> List[Dict[str, str]]:
    """Load prompt/completion pairs from SYNAX JSONL corpus into chat format."""
    records: List[Dict[str, str]] = []
    for raw in corpus_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        item = json.loads(line)
        prompt = str(item.get("prompt") or "").strip()
        completion = str(item.get("completion") or "").strip()
        if prompt and completion:
            records.append({"prompt": prompt, "completion": completion})
    return records


def format_chat_text(prompt: str, completion: str) -> str:
    return (
        "<|im_start|>system\n"
        "You are SYNAX-Core, a sovereign multilingual AI created by Dr. Ömer Faruk Aydın.<|im_end|>\n"
        f"<|im_start|>user\n{prompt}<|im_end|>\n"
        f"<|im_start|>assistant\n{completion}<|im_end|>"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune SYNAX-Core LoRA adapter from JSONL corpus.")
    parser.add_argument("--corpus", required=True, type=Path, help="Path to SYNAX JSONL corpus file")
    parser.add_argument("--base-model", default="Qwen/Qwen2.5-7B-Instruct", help="HuggingFace base model ID")
    parser.add_argument("--output-dir", default="./synax-core-lora", type=Path, help="Directory to save LoRA weights")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--batch-size", type=int, default=2)
    args = parser.parse_args()

    records = load_corpus_records(args.corpus)
    if len(records) < 10:
        raise SystemExit(f"En az 10 doğrulanmış örnek gerekli (bulunan: {len(records)}).")

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import SFTConfig, SFTTrainer

    dataset = Dataset.from_list([{"text": format_chat_text(r["prompt"], r["completion"])} for r in records])
    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=bnb,
        device_map="auto",
    )
    lora_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    train_cfg = SFTConfig(
        output_dir=str(args.output_dir),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=4,
        learning_rate=args.lr,
        bf16=torch.cuda.is_available(),
        logging_steps=5,
        save_strategy="epoch",
        dataset_text_field="text",
    )
    trainer = SFTTrainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=dataset,
        peft_config=lora_cfg,
        args=train_cfg,
    )
    trainer.train()
    trainer.save_model(str(args.output_dir))
    tokenizer.save_pretrained(str(args.output_dir))
    print(f"SYNAX-Core LoRA ağırlıkları kaydedildi: {args.output_dir}")


if __name__ == "__main__":
    main()
