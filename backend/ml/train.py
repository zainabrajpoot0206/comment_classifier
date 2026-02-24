import pandas as pd
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from preprocess import clean_text

# Load dataset
data = pd.read_csv("dataset/comments.csv")

# Preprocess text
data["comment_text"] = data["comment_text"].apply(clean_text)
X = data["comment_text"]

# Labels: toxic or good
data["label"] = data["toxic"].apply(lambda x: "toxic" if x == 1 else "good")
y = data["label"]

# Vectorize
vectorizer = TfidfVectorizer(stop_words="english")
X_vec = vectorizer.fit_transform(X)

# Train model
model = LogisticRegression()
model.fit(X_vec, y)

# Save model & vectorizer
pickle.dump(model, open("backend/model/classifier.pkl", "wb"))
pickle.dump(vectorizer, open("backend/model/vectorizer.pkl", "wb"))

print("✅ Model trained successfully")
