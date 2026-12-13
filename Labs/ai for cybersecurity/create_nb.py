import json
import os

notebook = {
    "cells": [],
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

def add_markdown(source):
    notebook["cells"].append({
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" if i < len(source.split('\n')) - 1 else line for i, line in enumerate(source.split('\n'))]
    })

def add_code(source):
    notebook["cells"].append({
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" if i < len(source.split('\n')) - 1 else line for i, line in enumerate(source.split('\n'))]
    })

add_markdown("""# Adversarial Robustness and Model Explainability

This notebook explores adversarial attacks on a Convolutional Neural Network (CNN) trained on the MNIST dataset. We will use the Adversarial Robustness Toolbox (ART) to generate Fast Gradient Sign Method (FGSM) attacks. 

Furthermore, we will explore different activation functions and utilize explainability techniques like SHAP and LIME to interpret the model's predictions on both clean and adversarial examples.""")

add_code("!pip install adversarial-robustness-toolbox shap lime scikit-image")

add_markdown("""## 1. Importing Libraries

We import necessary libraries for deep learning (TensorFlow/Keras), data manipulation (NumPy), visualization (Matplotlib), adversarial attacks (ART), and explainability (SHAP, LIME).""")

add_code("""import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf
tf.compat.v1.disable_v2_behavior() # Sometimes needed for SHAP with TF2

from tensorflow.keras.datasets import mnist
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense
from tensorflow.keras.utils import to_categorical

from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

# ART imports
from art.estimators.classification import TensorFlowV2Classifier
from art.attacks.evasion import FastGradientMethod

# Explainability imports
import shap
from lime import lime_image
from skimage.segmentation import mark_boundaries""")

add_markdown("""## 2. Data Loading and Preprocessing

We load the MNIST dataset and normalize the pixel values to the range [0, 1]. We also expand the dimensions to include a channel dimension (required by CNNs) and one-hot encode the labels.""")

add_code("""# Load data
(x_train, y_train), (x_test, y_test) = mnist.load_data()

print(f"Training data shape: {x_train.shape}")
print(f"Testing data shape: {x_test.shape}")

# Normalize and expand dimensions
x_train = x_train.astype("float32") / 255.0
x_test = x_test.astype("float32") / 255.0

x_train = np.expand_dims(x_train, -1)
x_test = np.expand_dims(x_test, -1)

# One-hot encode labels
y_train_cat = to_categorical(y_train)
y_test_cat = to_categorical(y_test)""")

add_markdown("""## 3. Data Visualization

Let's visualize the first 10 images from the training set.""")

add_code("""plt.figure(figsize=(10, 4))
for i in range(10):
    plt.subplot(2, 5, i + 1)
    plt.imshow(x_train[i].reshape(28, 28), cmap="gray")
    plt.title(str(y_train[i]))
    plt.axis("off")
plt.show()""")

add_markdown("""## 4. Activation Functions

Before defining the model, let's look at some common activation functions:

1.  **ReLU (Rectified Linear Unit)**: $f(x) = \max(0, x)$
    *   **When to use**: Default choice for hidden layers in CNNs and Deep Neural Networks. It is computationally efficient and helps mitigate the vanishing gradient problem.
2.  **Sigmoid**: $f(x) = \\frac{1}{1 + e^{-x}}$
    *   **When to use**: Often used in the output layer for binary classification. Not recommended for deep hidden layers due to the vanishing gradient problem.
3.  **Tanh (Hyperbolic Tangent)**: $f(x) = \\frac{e^x - e^{-x}}{e^x + e^{-x}}$
    *   **When to use**: Can be used in hidden layers, generally performs better than sigmoid because it is zero-centered, making optimization easier.
4.  **Softmax**: $f(x_i) = \\frac{e^{x_i}}{\sum_j e^{x_j}}$
    *   **When to use**: Used in the output layer of a multi-class classification problem (like our MNIST digit recognition). It outputs a probability distribution over the classes.

In our model, we'll parameterize the activation function so you can experiment with different options.""")

add_code("""def create_model(activation_fn="relu"):
    print(f"Building model with {activation_fn} activation...")
    model = Sequential()
    
    # Convolutional layers extract spatial features
    model.add(Conv2D(32, (3, 3), activation=activation_fn, input_shape=(28, 28, 1)))
    model.add(MaxPooling2D())
    
    model.add(Conv2D(64, (3, 3), activation=activation_fn))
    model.add(MaxPooling2D())
    
    # Flatten transforms 2D features into a 1D vector for Dense layers
    model.add(Flatten())
    
    model.add(Dense(128, activation=activation_fn))
    
    # Output layer uses softmax for multi-class classification
    model.add(Dense(10, activation="softmax"))
    
    model.compile(
        optimizer="adam",
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )
    return model

# Options: "relu", "sigmoid", "tanh", "elu"
# Change the parameter below to experiment with different activations!
model = create_model(activation_fn="relu")
model.summary()""")

add_markdown("""## 5. Model Training

We train the model for 5 epochs using a batch size of 128. We also split 20% of the training data for validation to monitor for overfitting.""")

add_code("""history = model.fit(
    x_train,
    y_train_cat,
    epochs=5,
    batch_size=128,
    validation_split=0.2,
    verbose=1
)

# Plot training history
plt.figure(figsize=(8, 4))
plt.plot(history.history["accuracy"], label="Training Accuracy")
plt.plot(history.history["val_accuracy"], label="Validation Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()
plt.title("Model Accuracy Over Epochs")
plt.show()""")

add_markdown("""## 6. Evaluating on Clean Data

Let's evaluate our model's performance on the original, unmodified test dataset.""")

add_code("""pred = model.predict(x_test)
pred_labels = np.argmax(pred, axis=1)

original_accuracy = accuracy_score(y_test, pred_labels)
print(f"Accuracy on original test data: {original_accuracy:.4f}")""")

add_markdown("""## 7. Generating Adversarial Examples (FGSM)

The **Fast Gradient Sign Method (FGSM)** is an evasion attack that adds a small amount of carefully crafted noise to the input image to fool the model. It uses the gradients of the loss with respect to the input data to determine the direction of the noise.

Formula: $x_{adv} = x + \epsilon \cdot \\text{sign}(\\nabla_x J(\\theta, x, y))$
where $\epsilon$ controls the magnitude of the perturbation.""")

add_code("""# Create an ART classifier from our Keras model
classifier = TensorFlowV2Classifier(
    model=model,
    loss_object=tf.keras.losses.CategoricalCrossentropy(),
    input_shape=(28, 28, 1),
    nb_classes=10
)

# Initialize the FGSM attack
# epsilon is the maximum perturbation, higher means more noise and likely higher attack success
eps_value = 0.20
attack = FastGradientMethod(estimator=classifier, eps=eps_value)

# Generate adversarial examples for the test set
print("Generating adversarial examples...")
x_test_adv = attack.generate(x=x_test)

# Predict on adversarial examples
pred_adv = model.predict(x_test_adv)
adv_labels = np.argmax(pred_adv, axis=1)

adv_accuracy = accuracy_score(y_test, adv_labels)
print(f"Accuracy on adversarial test data: {adv_accuracy:.4f}")""")

add_markdown("""## 8. Vulnerability Assessment Report

We calculate metrics to quantify how vulnerable our model is to the generated attack.""")

add_code("""attack_success = np.mean(pred_labels != adv_labels)
accuracy_drop = (original_accuracy - adv_accuracy) * 100
robustness = adv_accuracy / original_accuracy
vulnerability = (1 - robustness) * 10

if vulnerability < 3:
    risk = "Low"
elif vulnerability < 6:
    risk = "Medium"
elif vulnerability < 8:
    risk = "High"
else:
    risk = "Critical"

print("="*60)
print("AI MODEL VULNERABILITY ASSESSMENT REPORT")
print("="*60)
print(f"Original Accuracy      : {original_accuracy:.4f}")
print(f"Adversarial Accuracy   : {adv_accuracy:.4f}")
print(f"Accuracy Drop (%)      : {accuracy_drop:.2f}%")
print(f"Attack Success Rate    : {attack_success*100:.2f}%")
print(f"Robustness Score       : {robustness:.4f}")
print(f"Vulnerability Score    : {vulnerability:.4f} (out of 10)")
print(f"Risk Level             : {risk}")
print("="*60)""")

add_markdown("""## 9. Visualizing Original vs. Adversarial Examples

Let's look at the noise added by FGSM. The adversarial images often look identical to human eyes but cause the model to make incorrect predictions.""")

add_code("""plt.figure(figsize=(12, 6))

for i in range(5):
    # Original image
    plt.subplot(2, 5, i + 1)
    plt.imshow(x_test[i].reshape(28, 28), cmap="gray")
    plt.title(f"Orig: {y_test[i]}\\nPred: {pred_labels[i]}")
    plt.axis("off")
    
    # Adversarial image
    plt.subplot(2, 5, i + 6)
    plt.imshow(x_test_adv[i].reshape(28, 28), cmap="gray")
    plt.title(f"Adv: {y_test[i]}\\nPred: {adv_labels[i]}")
    plt.axis("off")

plt.tight_layout()
plt.show()""")

add_markdown("""## 10. Explainability with SHAP

**SHAP (SHapley Additive exPlanations)** is a game theoretic approach to explain the output of any machine learning model. It connects optimal credit allocation with local explanations using the classic Shapley values from cooperative game theory.

We will use `GradientExplainer` to see which pixels contributed most to the prediction of both a clean image and its adversarial counterpart. Red pixels increase the probability of a class, while blue pixels decrease it.""")

add_code("""# Select an image that was correctly classified originally but misclassified after attack
misclassified_indices = np.where((pred_labels == y_test) & (adv_labels != y_test))[0]

if len(misclassified_indices) > 0:
    idx = misclassified_indices[0]
else:
    print("No misclassified examples found by adversarial attack. Picking the first one.")
    idx = 0

img_orig = x_test[idx:idx+1]
img_adv = x_test_adv[idx:idx+1]
label_true = y_test[idx]
label_adv_pred = adv_labels[idx]

print(f"True Label: {label_true}")
print(f"Adversarial Prediction: {label_adv_pred}")

# We use a subset of training data as background for SHAP
background = x_train[np.random.choice(x_train.shape[0], 100, replace=False)]

# Create a SHAP explainer
# Note: DeepExplainer or GradientExplainer can be used for neural networks
explainer = shap.GradientExplainer(model, background)

# Calculate SHAP values for the original and adversarial image
shap_values_orig = explainer.shap_values(img_orig)
shap_values_adv = explainer.shap_values(img_adv)

# Plot SHAP values for the original image
print("SHAP Explanations for ORIGINAL Image:")
shap.image_plot(shap_values_orig, -img_orig)

# Plot SHAP values for the adversarial image
print("SHAP Explanations for ADVERSARIAL Image:")
shap.image_plot(shap_values_adv, -img_adv)""")

add_markdown("""## 11. Explainability with LIME

**LIME (Local Interpretable Model-agnostic Explanations)** explains the predictions of any classifier in an interpretable and faithful manner, by learning an interpretable model locally around the prediction. 

For images, LIME segments the image into "superpixels" and turns them on/off to see how the prediction changes, highlighting the regions that were most important for the prediction.""")

add_code("""# LIME expects images to have 3 channels (RGB) by default for image explainer, 
# though we can trick it or adapt. We'll convert our grayscale to RGB-like.
def predict_fn(images):
    # LIME passes (N, 28, 28, 3) images. We need to convert them back to (N, 28, 28, 1) grayscale.
    gray_images = np.mean(images, axis=-1, keepdims=True)
    return model.predict(gray_images)

# Create LIME Image Explainer
explainer_lime = lime_image.LimeImageExplainer()

# --- LIME on Original Image ---
# Convert grayscale to RGB-like for LIME
img_orig_rgb = np.repeat(img_orig[0], 3, axis=-1)

# Explain prediction
print("Generating LIME explanation for original image...")
explanation_orig = explainer_lime.explain_instance(
    img_orig_rgb.astype('double'), 
    predict_fn, 
    top_labels=1, 
    hide_color=0, 
    num_samples=500
)

# Get image and mask for the top predicted class
temp_orig, mask_orig = explanation_orig.get_image_and_mask(
    explanation_orig.top_labels[0], 
    positive_only=True, 
    num_features=5, 
    hide_rest=False
)

# --- LIME on Adversarial Image ---
img_adv_rgb = np.repeat(img_adv[0], 3, axis=-1)

print("Generating LIME explanation for adversarial image...")
explanation_adv = explainer_lime.explain_instance(
    img_adv_rgb.astype('double'), 
    predict_fn, 
    top_labels=1, 
    hide_color=0, 
    num_samples=500
)

temp_adv, mask_adv = explanation_adv.get_image_and_mask(
    explanation_adv.top_labels[0], 
    positive_only=True, 
    num_features=5, 
    hide_rest=False
)

# Plotting
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 5))

# Mark boundaries of the superpixels on the images
ax1.imshow(mark_boundaries(temp_orig, mask_orig))
ax1.set_title(f"LIME - Original Image\\nPred: {pred_labels[idx]}")
ax1.axis('off')

ax2.imshow(mark_boundaries(temp_adv, mask_adv))
ax2.set_title(f"LIME - Adversarial Image\\nPred: {adv_labels[idx]}")
ax2.axis('off')

plt.tight_layout()
plt.show()""")

# Output the notebook
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp2_enhanced.ipynb")
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(notebook, f, indent=1)
    
print(f"Notebook successfully generated at: {output_path}")
