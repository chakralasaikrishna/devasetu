import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import pickle

# Load training data
data = pd.read_csv("ai/crowd_data.csv")

# Separate input and output
X = data[["day_of_week", "is_festival", "is_holiday", "month"]]
y = data["expected_crowd"]

# Train the AI model
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X, y)

# Save the trained model
with open("ai/crowd_model.pkl", "wb") as file:
    pickle.dump(model, file)

print("AI Crowd Prediction Model Trained Successfully!")