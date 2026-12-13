import torch
from transformers import (
    BertTokenizer,
    BertForSequenceClassification,
    Trainer,
    TrainingArguments,
    pipeline
)
from datasets import Dataset

def main():
    print("=== PART 1: Fine-tuning BERT for Custom Text Classification (Sentiment Analysis) ===")
    
    # 1. Prepare a custom dummy dataset
    # In a real scenario, you would load your data using datasets.load_dataset()
    data = {
        "text": [
            "I absolutely loved this movie, it was fantastic!",
            "The food was terrible and the service was bad.",
            "What a great experience, highly recommended.",
            "I will never go back there again, worst day ever.",
            "The product is okay, but could be better.",
            "Amazing quality, very happy with my purchase."
        ],
        "label": [1, 0, 1, 0, 0, 1]  # 1: Positive, 0: Negative
    }
    
    dataset = Dataset.from_dict(data)
    
    # Split into train and test
    dataset = dataset.train_test_split(test_size=0.2)
    train_dataset = dataset["train"]
    eval_dataset = dataset["test"]

    # 2. Load Tokenizer and tokenize the dataset
    model_name = "bert-base-uncased"
    tokenizer = BertTokenizer.from_pretrained(model_name)

    def tokenize_function(examples):
        return tokenizer(examples["text"], padding="max_length", truncation=True, max_length=64)

    tokenized_train = train_dataset.map(tokenize_function, batched=True)
    tokenized_eval = eval_dataset.map(tokenize_function, batched=True)

    # 3. Load the pre-trained BERT model for sequence classification
    # We specify num_labels=2 for binary classification (Sentiment: Positive/Negative)
    model = BertForSequenceClassification.from_pretrained(model_name, num_labels=2)

    # 4. Set up Training Arguments and Trainer
    training_args = TrainingArguments(
        output_dir="./results",
        num_train_epochs=3,              # Number of epochs (low for demonstration)
        per_device_train_batch_size=2,
        per_device_eval_batch_size=2,
        warmup_steps=10,
        weight_decay=0.01,
        logging_dir="./logs",
        logging_steps=2,
        evaluation_strategy="epoch",
        # Use cpu for quick testing if no GPU is available
        use_cpu=not torch.cuda.is_available() 
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_train,
        eval_dataset=tokenized_eval,
    )

    # 5. Fine-tune the model
    print("Starting training...")
    trainer.train()
    print("Training completed.\n")

    # 6. Use the fine-tuned model for Text Classification / Sentiment Analysis
    print("=== PART 2: Using the Fine-Tuned Model for Inference ===")
    
    # We can create a pipeline using our fine-tuned model and tokenizer
    classifier = pipeline("text-classification", model=model, tokenizer=tokenizer, device=0 if torch.cuda.is_available() else -1)
    
    test_sentences = [
        "This is a wonderful piece of work!",
        "I am extremely disappointed with the result."
    ]
    
    print("\nInference Results (Sentiment Analysis / Custom Classification):")
    for sentence in test_sentences:
        result = classifier(sentence)
        label = "Positive" if result[0]['label'] == 'LABEL_1' else "Negative"
        score = result[0]['score']
        print(f"Text: '{sentence}'")
        print(f"Prediction: {label} (Confidence: {score:.4f})\n")


    print("=== PART 3: Summarization ===")
    # Note: Standard BERT is an encoder-only model, which makes it great for classification
    # but not designed for generative tasks like text summarization.
    # For generative summarization, encoder-decoder models like BART or T5 are standard.
    # Here, we demonstrate summarization using Hugging Face's pipeline, which will default
    # to an appropriate model (like DistilBART) if no specific model is provided.
    
    summarizer = pipeline("summarization")
    
    long_text = (
        "BERT (Bidirectional Encoder Representations from Transformers) is a transformer-based "
        "machine learning technique for natural language processing (NLP) pre-training developed by Google. "
        "BERT was created and published in 2018 by Jacob Devlin and his colleagues from Google. "
        "In 2019, Google announced that it had begun leveraging BERT in its search engine, and by late 2020 "
        "it was using BERT in almost every English-language query. BERT's main innovation is applying the "
        "bidirectional training of Transformer, a popular attention model, to language modelling. This is in "
        "contrast to previous efforts which looked at a text sequence either from left to right or combined "
        "left-to-right and right-to-left training. The paper's results show that a language model which is "
        "bidirectionally trained can have a deeper sense of language context and flow than single-direction "
        "language models."
    )

    print("Original Text to Summarize:")
    print(long_text)
    print("\nGenerating Summary...")
    
    # We set max_length and min_length to control the summary size
    summary_result = summarizer(long_text, max_length=50, min_length=20, do_sample=False)
    
    print("\nSummary:")
    print(summary_result[0]['summary_text'])


if __name__ == "__main__":
    main()
