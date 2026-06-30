python
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import joblib
import json
from pathlib import Path

class CowHealthPredictor:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.features = ['temperature', 'heart_rate', 'activity',
                        'temp_change', 'hr_change', 'act_change']
        
    def prepare_features(self, readings):
        """Подготовка признаков для модели"""
        if len(readings) < 6:
            return None
            
        df = pd.DataFrame(readings)
        df = df.sort_values('timestamp')
        
        # Текущие значения
        current = df.iloc[-1]
        previous = df.iloc[-2] if len(df) > 1 else current
        
        features = {
            'temperature': current['temperature'],
            'heart_rate': current['heart_rate'],
            'activity': current['activity'],
            'temp_change': current['temperature'] - previous['temperature'],
            'hr_change': current['heart_rate'] - previous['heart_rate'],
            'act_change': current['activity'] - previous['activity']
        }
        
        return np.array([list(features.values())])
    
    def train(self, data_path):
        """Обучение модели на исторических данных"""
        df = pd.read_csv(data_path)
        
        X = df[self.features].values
        y = df['health_status'].values  # 0 - здоров, 1 - предупреждение, 2 - критично
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self.model.fit(X_train_scaled, y_train)
        
        accuracy = self.model.score(X_test_scaled, y_test)
        print(f"Model accuracy: {accuracy:.2f}")
        
        # Сохранение модели
        self.save('models/cow_health_model.pkl')
        
        return accuracy
    
    def predict(self, readings):
        """Прогнозирование состояния здоровья"""
        if self.model is None:
            self.load('models/cow_health_model.pkl')
        
        features = self.prepare_features(readings)
        if features is None:
            return 0, "Недостаточно данных"
        
        features_scaled = self.scaler.transform(features)
        prediction = self.model.predict(features_scaled)[0]
        probabilities = self.model.predict_proba(features_scaled)[0]
        
        statuses = {
            0: ("healthy", "Здорово", f"{probabilities[0]:.1%}"),
            1: ("warning", "Требует внимания", f"{probabilities[1]:.1%}"),
            2: ("critical", "Критичное состояние", f"{probabilities[2]:.1%}")
        }
        
        return prediction, statuses[prediction]
    
    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler
        }, path)
    
    def load(self, path):
        data = joblib.load(path)
        self.model = data['model']
        self.scaler = data['scaler']

# Пример использования
if __name__ == "__main__":
    # Генерация синтетических данных для обучения
    np.random.seed(42)
    n_samples = 1000
    
    data = []
    for i in range(n_samples):
        temp = 38.5 + np.random.normal(0, 0.5)
        hr = 60 + np.random.normal(0, 10)
        act = 0.5 + np.random.normal(0, 0.3)
        
        # Статус зависит от отклонений
        status = 0
        if temp > 39.5 or temp < 37.5:
            status += 1
        if hr > 90:
            status += 1
        if act > 1.5:
            status += 1
        status = min(status, 2)
        
        data.append({
            'temperature': temp,
            'heart_rate': hr,
            'activity': act,
            'temp_change': np.random.normal(0, 0.3),
            'hr_change': np.random.normal(0, 5),
            'act_change': np.random.normal(0, 0.2),
            'health_status': status
        })
    
    df = pd.DataFrame(data)
    df.to_csv('data/training_data.csv', index=False)
    
    # Обучение модели
    predictor = CowHealthPredictor()
    predictor.train('data/training_data.csv')
