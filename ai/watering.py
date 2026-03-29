import numpy as np
import pandas as pd
import joblib
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.svm import SVC
import os

# import Dataset
df = pd.read_csv('./ai/smart_irrigation_dataset.csv')
df = df.drop(columns=['water_duration'])  

def get_growth_phase(day):
    if day <= 10:
        return "early"
    elif day <= 40:
        return "mid"
    else:
        return "mature"

df["growth_phase"] = df["day_of_growth"].apply(get_growth_phase)

# Seperate features and target
X = df.drop(columns=['water_action'])
y = df['water_action']


# Seperate Numerical and Categorical attributes
num_attributes = ['last_watered_hours','temperature','humidity','day_of_growth','water_duration_last']
cat_attributes = ['growth_phase','plant_stage']

# Build pipeline
def build_pipeline(num_attributes, cat_attributes):
    num_pipeline = Pipeline([
        ('scaler', StandardScaler())
    ])
    
    cat_pipeline = Pipeline([
        ('encoder', OneHotEncoder())
    ])
    
    full_pipeline = ColumnTransformer([
        ('num', num_pipeline, num_attributes),
        ('cat', cat_pipeline, cat_attributes)
    ])
    
    return full_pipeline


# Build the full pipeline with SVC
model = SVC(kernel='rbf', C=1, gamma='scale')

# Build the Pipeline
pipeline = build_pipeline(num_attributes, cat_attributes)

# Prepare the data
X_prepared = pipeline.fit_transform(X)

# Train the model
model.fit(X_prepared, y)

# Save the model and pipeline
joblib.dump(model, './pkl_files/watering_model.pkl')
joblib.dump(pipeline, './pkl_files/watering_pipeline.pkl')
joblib.dump(df.columns.tolist(), './pkl_files/watering_features.pkl')

print("Model and pipeline saved successfully.")