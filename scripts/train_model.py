#!/usr/bin/env python3
"""
Script to train the AI model on extracted book data
"""

import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

import argparse
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
    DataCollatorForLanguageModeling
)
from datasets import Dataset
import torch
from app.config.settings import settings

def parse_args():
    parser = argparse.ArgumentParser(description='Train AI Code Explainer Model')
    parser.add_argument('--model-name', default=settings.MODEL_NAME,
                       help='Base model to fine-tune')
    parser.add_argument('--data-path', required=True,
                       help='Path to processed training data')
    parser.add_argument('--output-dir', default='./data/models_storage',
                       help='Directory to save trained model')
    parser.add_argument('--epochs', type=int, default=3,
                       help='Number of training epochs')
    parser.add_argument('--batch-size', type=int, default=8,
                       help='Training batch size')
    return parser.parse_args()

def load_data(data_path):
    """Load and prepare training data"""
    # This is a placeholder - implement actual data loading logic
    train_data = [
        {
            "instruction": "Explain this code",
            "input": "def hello(): print('Hello World')",
            "output": "This function prints Hello World when called"
        },
        # Add more training examples
    ]
    
    return Dataset.from_list(train_data)

def train_model(args):
    """Main training function"""
    print("🚀 Starting model training...")
    
    # Load base model and tokenizer
    print(f"📥 Loading base model: {args.model_name}")
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    model = AutoModelForCausalLM.from_pretrained(
        args.model_name,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        device_map="auto"
    )
    
    # Add padding token if missing
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    
    # Load and prepare data
    print("📊 Loading training data...")
    dataset = load_data(args.data_path)
    
    # Tokenize data
    def tokenize_function(examples):
        return tokenizer(
            examples["input"],
            truncation=True,
            padding="max_length",
            max_length=512
        )
    
    tokenized_dataset = dataset.map(tokenize_function, batched=True)
    
    # Training arguments
    training_args = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        warmup_steps=500,
        weight_decay=0.01,
        logging_dir=f"{args.output_dir}/logs",
        logging_steps=10,
        save_strategy="epoch",
        save_total_limit=2,
        load_best_model_at_end=True,
        report_to="wandb" if os.getenv("WANDB_API_KEY") else "none",
    )
    
    # Create trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset,
        data_collator=DataCollatorForLanguageModeling(
            tokenizer=tokenizer,
            mlm=False
        ),
    )
    
    # Start training
    print("🏋️ Starting training...")
    trainer.train()
    
    # Save model
    print(f"💾 Saving model to {args.output_dir}")
    trainer.save_model()
    tokenizer.save_pretrained(args.output_dir)
    
    print("✅ Training complete!")

if __name__ == "__main__":
    args = parse_args()
    train_model(args)