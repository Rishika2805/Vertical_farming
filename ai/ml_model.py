"""
Machine Learning model for watering decisions using Random Forest.
Trains on synthetic data and predicts whether watering is needed.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import joblib
import os

class WateringPredictor:
    def __init__(self, model_path=None):
        self.model = None
        self.label_encoder = LabelEncoder()
        self.feature_names = ['hours_since_last_water', 'temperature', 'humidity', 'growth_stage_encoded']
        self.model_path = model_path
        
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
        else:
            self.train_on_synthetic_data()
            if model_path:
                self.save_model(model_path)

    def train_on_synthetic_data(self):
        """
        Generate synthetic data for training a Random Forest classifier.
        Features:
            - hours_since_last_water: 0-48
            - temperature (°C): 15-30
            - humidity (%): 40-80
            - growth_stage: 'Seedling', 'Vegetative', 'Flowering', 'Mature'
        Target: 1 = need water, 0 = don't need water
        """
        np.random.seed(42)
        n_samples = 1000

        # Generate features
        hours_since_last_water = np.random.uniform(0, 48, n_samples)
        temperature = np.random.uniform(15, 30, n_samples)
        humidity = np.random.uniform(40, 80, n_samples)
        growth_stage = np.random.choice(['Seedling', 'Vegetative', 'Flowering', 'Mature'], n_samples)

        # Encode growth stage
        growth_stage_encoded = self.label_encoder.fit_transform(growth_stage)

        # Create target: water if hours > 12 OR (hours > 6 and (temp>25 or humidity<50))
        target = []
        for h, t, hum, g_enc in zip(hours_since_last_water, temperature, humidity, growth_stage_encoded):
            water = 0
            if h > 12:
                water = 1
            elif h > 6:
                if t > 25 or hum < 50:
                    water = 1
                # growth stage factor: vegetative and flowering need more water
                if g_enc in [1, 2]:  # 1=Vegetative, 2=Flowering
                    water = 1
            target.append(water)

        X = np.column_stack((hours_since_last_water, temperature, humidity, growth_stage_encoded))
        y = np.array(target)

        # Train model
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X, y)
        print("Synthetic model trained.")

    def predict(self, hours_since_last_water, temperature, humidity, growth_stage):
        """
        Predict whether watering is needed.
        Returns 1 (water) or 0 (no water).
        """
        if self.model is None:
            raise ValueError("Model not loaded/trained.")
        # Encode growth stage
        growth_encoded = self.label_encoder.transform([growth_stage])[0]
        X = np.array([[hours_since_last_water, temperature, humidity, growth_encoded]])
        return self.model.predict(X)[0]

    def save_model(self, path):
        """Save the model to disk."""
        # Ensure directory exists
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
        joblib.dump({'model': self.model, 'label_encoder': self.label_encoder}, path)
        print(f"Model saved to {path}")

    def load_model(self, path):
        """Load the model from disk."""
        data = joblib.load(path)
        self.model = data['model']
        self.label_encoder = data['label_encoder']
        print(f"Model loaded from {path}")

if __name__ == "__main__":
    # When run directly, train and save the model to ai/model.pkl
    model_path = os.path.join(os.path.dirname(__file__), 'model.pkl')
    predictor = WateringPredictor(model_path)
    print("Model trained and saved.")