"""
AI Website Builder - Generator Model
Task 4: Advanced AI Application
DevAlpha Technologies Internship

This module implements a local machine learning model for predicting
website structures from natural language descriptions.
"""

import os
import re
import json
import pickle
import logging
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass, field
from collections import Counter
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.feature_extraction import DictVectorizer
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import (
    classification_report, 
    confusion_matrix, 
    accuracy_score,
    f1_score,
    precision_score,
    recall_score
)
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer

# Download NLTK data
try:
    nltk.download('stopwords', quiet=True)
except:
    pass
try:
    nltk.download('wordnet', quiet=True)
except:
    pass


@dataclass
class ModelConfig:
    """Configuration for the generator model"""
    max_features: int = 100
    n_estimators: int = 100
    max_depth: int = 10
    min_samples_split: int = 2
    min_samples_leaf: int = 1
    random_state: int = 42
    ngram_range: Tuple[int, int] = (1, 2)
    stop_words: str = 'english'
    use_tfidf: bool = True
    test_size: float = 0.2
    validation_size: float = 0.1
    cv_folds: int = 5
    model_dir: str = field(default_factory=lambda: os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models') if '__file__' in globals() else 'models')
    data_dir: str = field(default_factory=lambda: os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data') if '__file__' in globals() else 'data')
    output_dir: str = field(default_factory=lambda: os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output') if '__file__' in globals() else 'output')


class WebsiteFeatureExtractor:
    def __init__(self, config: ModelConfig):
        self.config = config
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))
        self.nlp = None
        try:
            import spacy
            self.nlp = spacy.load('en_core_web_sm')
        except:
            print("Warning: en_core_web_sm not found. Some features may be limited.")
            # Create a dummy nlp object if spacy isn't available
            class DummyDoc:
                def __init__(self, text):
                    self.ents = []
                def __iter__(self):
                    return iter([])
            class DummyNLP:
                def __call__(self, text):
                    return DummyDoc(text)
            self.nlp = DummyNLP()
        self.keyword_categories = {
            'website_types': {
                'portfolio': ['portfolio', 'gallery', 'photographer', 'artist', 'creative', 'work', 'showcase'],
                'business': ['business', 'company', 'corporate', 'enterprise', 'firm', 'office'],
                'blog': ['blog', 'article', 'post', 'news', 'author', 'writing', 'magazine'],
                'ecommerce': ['shop', 'store', 'product', 'cart', 'buy', 'sell', 'price', 'checkout'],
                'landing': ['landing', 'signup', 'subscribe', 'promo', 'campaign', 'lead'],
                'general': ['website', 'site', 'page', 'online', 'web']
            },
            'style_preferences': {
                'dark': ['dark', 'black', 'night', 'elegant', 'sleek', 'mysterious'],
                'light': ['light', 'white', 'clean', 'bright', 'airy', 'minimal'],
                'vibrant': ['vibrant', 'colorful', 'bold', 'bright', 'energetic', 'dynamic'],
                'minimalist': ['minimal', 'simple', 'clean', 'basic', 'sparse'],
                'professional': ['professional', 'corporate', 'formal', 'polished'],
                'modern': ['modern', 'contemporary', 'trendy', 'updated', 'fresh']
            },
            'features': {
                'gallery': ['gallery', 'images', 'photos', 'visual', 'showcase'],
                'contact_form': ['contact', 'form', 'email', 'reach', 'message'],
                'testimonials': ['testimonial', 'review', 'feedback', 'rating', 'client'],
                'pricing': ['price', 'plan', 'pricing', 'cost', 'package', 'subscription'],
                'shopping_cart': ['cart', 'shop', 'checkout', 'buy', 'purchase'],
                'newsletter': ['newsletter', 'subscribe', 'signup', 'email', 'mailing'],
                'social_media': ['social', 'facebook', 'instagram', 'twitter', 'linkedin'],
                'blog_posts': ['blog', 'post', 'article', 'content', 'writing'],
                'search': ['search', 'find', 'lookup', 'query'],
                'analytics': ['analytics', 'tracking', 'stats', 'data', 'report'],
                'user_accounts': ['account', 'login', 'register', 'user', 'profile'],
                'comments': ['comment', 'discussion', 'feedback', 'review']
            },
            'sections': {
                'home': ['home', 'main', 'landing', 'hero', 'intro'],
                'about': ['about', 'story', 'mission', 'vision', 'team'],
                'services': ['service', 'offer', 'provide', 'solution', 'expertise'],
                'portfolio': ['portfolio', 'work', 'project', 'case', 'showcase'],
                'blog': ['blog', 'post', 'article', 'news', 'writing'],
                'contact': ['contact', 'reach', 'email', 'form', 'connect'],
                'faq': ['faq', 'question', 'answer', 'help', 'support'],
                'testimonials': ['testimonial', 'review', 'client', 'feedback']
            },
            'business_types': {
                'photography': ['photo', 'photograph', 'camera', 'lens', 'image', 'picture'],
                'restaurant': ['restaurant', 'food', 'menu', 'dining', 'cafe', 'cuisine'],
                'consulting': ['consult', 'advisor', 'expert', 'strategy', 'solution'],
                'agency': ['agency', 'studio', 'creative', 'design', 'marketing'],
                'ecommerce': ['shop', 'store', 'product', 'retail', 'sell'],
                'tech': ['tech', 'software', 'app', 'digital', 'development'],
                'education': ['education', 'learn', 'course', 'training', 'tutor'],
                'health': ['health', 'medical', 'wellness', 'fitness', 'care']
            },
            'technical_requirements': {
                'responsive': ['responsive', 'mobile', 'phone', 'tablet', 'adaptive'],
                'seo': ['seo', 'search', 'optimization', 'rank', 'visibility'],
                'speed': ['fast', 'speed', 'performance', 'load', 'optimized'],
                'secure': ['secure', 'ssl', 'privacy', 'safe', 'protected'],
                'interactive': ['interactive', 'dynamic', 'animated', 'engage', 'live']
            }
        }

    def extract_features(self, text: str) -> Dict[str, float]:
        text_lower = text.lower()
        features = {}
        for category, subcategories in self.keyword_categories.items():
            for subcategory, keywords in subcategories.items():
                feature_name = f"kw_{category}_{subcategory}"
                count = sum(1 for kw in keywords if kw in text_lower)
                features[feature_name] = count
        features['text_length'] = len(text)
        features['word_count'] = len(text.split())
        features['char_count'] = len(text)
        features['avg_word_length'] = np.mean([len(w) for w in text.split()]) if text.split() else 0
        sentences = text.split('.')
        features['sentence_count'] = len([s for s in sentences if s.strip()])
        features['avg_sentence_length'] = features['word_count'] / max(1, features['sentence_count'])
        features['exclamation_count'] = text.count('!')
        features['question_count'] = text.count('?')
        features['uppercase_count'] = sum(1 for c in text if c.isupper())
        features['digit_count'] = sum(1 for c in text if c.isdigit())
        # Add dummy entity features
        for label in ['ORG', 'PERSON', 'GPE', 'DATE', 'PRODUCT', 'LOC', 'EVENT', 'MONEY']:
            features[f'entity_{label}'] = 0
        # Add dummy POS features
        for pos in ['NOUN', 'VERB', 'ADJ', 'ADV', 'PROPN', 'DET', 'ADP', 'CONJ']:
            features[f'pos_{pos}'] = 0
        # Add dummy sentiment features
        features['sentiment_polarity'] = 0.0
        features['sentiment_subjectivity'] = 0.5
        features['flesch_reading_ease'] = self.calculate_readability(text)
        return features

    def calculate_readability(self, text: str) -> float:
        words = text.split()
        sentences = text.split('.')
        if not words or not sentences:
            return 0
        word_count = len(words)
        sentence_count = len([s for s in sentences if s.strip()])
        syllable_count = sum(self.count_syllables(word) for word in words)
        if sentence_count == 0:
            return 0
        score = 206.835 - 1.015 * (word_count / sentence_count) - 84.6 * (syllable_count / word_count)
        return max(0, min(100, score))

    def count_syllables(self, word: str) -> int:
        word = word.lower()
        count = 0
        vowels = 'aeiou'
        prev_is_vowel = False
        for char in word:
            is_vowel = char in vowels
            if is_vowel and not prev_is_vowel:
                count += 1
            prev_is_vowel = is_vowel
        if word.endswith('e'):
            count -= 1
        return max(1, count)


class WebsiteTypePredictor:
    def __init__(self, config: ModelConfig):
        self.config = config
        self.feature_extractor = WebsiteFeatureExtractor(config)
        self.classifier = RandomForestClassifier(
            n_estimators=config.n_estimators,
            max_depth=config.max_depth,
            min_samples_split=config.min_samples_split,
            min_samples_leaf=config.min_samples_leaf,
            random_state=config.random_state
        )
        self.label_encoder = LabelEncoder()
        self.scaler = StandardScaler()
        self.is_trained = False
        self.feature_names = None

    def train(self, texts: List[str], labels: List[str]) -> Dict[str, Any]:
        print("Extracting features...")
        features = [self.feature_extractor.extract_features(text) for text in texts]
        X = self._features_to_array(features)
        y = self.label_encoder.fit_transform(labels)
        print("Training classifier...")
        X_scaled = self.scaler.fit_transform(X)
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=self.config.test_size, 
            random_state=self.config.random_state
        )
        self.classifier.fit(X_train, y_train)
        self.feature_names = list(features[0].keys()) if features else []
        y_pred = self.classifier.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        print(f"Model trained with accuracy: {accuracy:.3f}")
        from collections import Counter
        from sklearn.model_selection import StratifiedKFold, KFold
        
        min_class_size = min(Counter(y).values()) if len(y) > 0 else 0
        if len(y) < 2:
            cv_scores = np.array([1.0])
        elif min_class_size < 2:
            kf = KFold(
                n_splits=min(self.config.cv_folds, len(y)),
                shuffle=True,
                random_state=self.config.random_state
            )
            cv_scores = cross_val_score(
                self.classifier, X_scaled, y, 
                cv=kf
            )
        else:
            n_splits = min(self.config.cv_folds, min_class_size)
            skf = StratifiedKFold(
                n_splits=n_splits,
                shuffle=True,
                random_state=self.config.random_state
            )
            cv_scores = cross_val_score(
                self.classifier, X_scaled, y, 
                cv=skf
            )
        results = {
            'accuracy': accuracy,
            'cv_scores': cv_scores.tolist(),
            'cv_mean': cv_scores.mean(),
            'cv_std': cv_scores.std(),
            'classes': self.label_encoder.classes_.tolist()
        }
        self.is_trained = True
        return results

    def predict(self, text: str) -> Dict[str, Any]:
        if not self.is_trained:
            raise ValueError("Model not trained. Call train() first.")
        features = self.feature_extractor.extract_features(text)
        X = self._features_to_array([features])
        X_scaled = self.scaler.transform(X)
        pred = self.classifier.predict(X_scaled)[0]
        probs = self.classifier.predict_proba(X_scaled)[0]
        website_type = self.label_encoder.inverse_transform([pred])[0]
        confidence = max(probs)
        probabilities = dict(zip(self.label_encoder.classes_, probs))
        return {
            'type': website_type,
            'confidence': confidence,
            'probabilities': probabilities,
            'top_predictions': self._get_top_predictions(probabilities, 3)
        }

    def _features_to_array(self, features: List[Dict]) -> np.ndarray:
        if not features:
            return np.array([])
        all_keys = sorted(set().union(*[f.keys() for f in features]))
        self._feature_keys = all_keys
        X = np.zeros((len(features), len(all_keys)))
        for i, f in enumerate(features):
            for j, key in enumerate(all_keys):
                X[i, j] = f.get(key, 0)
        return X

    def _get_top_predictions(self, probabilities: Dict, n: int) -> List[Dict]:
        sorted_probs = sorted(probabilities.items(), key=lambda x: x[1], reverse=True)
        return [{'type': t, 'probability': p} for t, p in sorted_probs[:n]]


class StylePredictor:
    def __init__(self, config: ModelConfig):
        self.config = config
        self.feature_extractor = WebsiteFeatureExtractor(config)
        self.classifier = RandomForestClassifier(
            n_estimators=config.n_estimators,
            max_depth=config.max_depth,
            random_state=config.random_state
        )
        self.label_encoder = LabelEncoder()
        self.scaler = StandardScaler()
        self.is_trained = False
        self._feature_keys = None

    def train(self, texts: List[str], styles: List[str]) -> Dict[str, Any]:
        features = [self.feature_extractor.extract_features(text) for text in texts]
        X = self._features_to_array(features)
        y = self.label_encoder.fit_transform(styles)
        X_scaled = self.scaler.fit_transform(X)
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=self.config.test_size,
            random_state=self.config.random_state
        )
        self.classifier.fit(X_train, y_train)
        self.is_trained = True
        y_pred = self.classifier.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        return {
            'accuracy': accuracy,
            'classes': self.label_encoder.classes_.tolist()
        }

    def predict(self, text: str) -> Dict[str, Any]:
        if not self.is_trained:
            raise ValueError("Model not trained. Call train() first.")
        features = self.feature_extractor.extract_features(text)
        X = self._features_to_array([features])
        X_scaled = self.scaler.transform(X)
        pred = self.classifier.predict(X_scaled)[0]
        probs = self.classifier.predict_proba(X_scaled)[0]
        style = self.label_encoder.inverse_transform([pred])[0]
        return {
            'style': style,
            'confidence': max(probs),
            'probabilities': dict(zip(self.label_encoder.classes_, probs))
        }

    def _features_to_array(self, features: List[Dict]) -> np.ndarray:
        if not features:
            return np.array([])
        all_keys = sorted(set().union(*[f.keys() for f in features]))
        self._feature_keys = all_keys
        X = np.zeros((len(features), len(all_keys)))
        for i, f in enumerate(features):
            for j, key in enumerate(all_keys):
                X[i, j] = f.get(key, 0)
        return X


class FeatureDetector:
    def __init__(self, config: ModelConfig):
        self.config = config
        self.feature_extractor = WebsiteFeatureExtractor(config)
        self.feature_keywords = {
            'gallery': ['gallery', 'images', 'photos', 'showcase'],
            'contact_form': ['contact', 'form', 'email', 'reach'],
            'testimonials': ['testimonial', 'review', 'feedback'],
            'pricing': ['price', 'plan', 'pricing', 'cost'],
            'shopping_cart': ['cart', 'shop', 'checkout', 'buy'],
            'newsletter': ['newsletter', 'subscribe', 'signup'],
            'social_media': ['social', 'facebook', 'twitter', 'instagram'],
            'blog_posts': ['blog', 'post', 'article', 'writing'],
            'search': ['search', 'find', 'lookup'],
            'analytics': ['analytics', 'tracking', 'stats'],
            'user_accounts': ['account', 'login', 'register'],
            'comments': ['comment', 'discussion', 'feedback']
        }
        self.threshold = 0.2

    def detect_features(self, text: str) -> Dict[str, Dict[str, Any]]:
        text_lower = text.lower()
        results = {}
        for feature, keywords in self.feature_keywords.items():
            count = sum(1 for kw in keywords if kw in text_lower)
            max_count = len(keywords)
            confidence = min(1.0, count / max_count)
            requested = confidence >= self.threshold
            results[feature] = {
                'requested': requested,
                'confidence': confidence,
                'keyword_matches': count
            }
        return results


class StructureGenerator:
    def __init__(self):
        self.section_templates = {
            'home': {
                'priority': 1,
                'required': True,
                'components': ['hero', 'headline', 'cta']
            },
            'about': {
                'priority': 2,
                'required': False,
                'components': ['bio', 'mission', 'team']
            },
            'services': {
                'priority': 3,
                'required': False,
                'components': ['service_list', 'features']
            },
            'portfolio': {
                'priority': 3,
                'required': False,
                'components': ['gallery', 'projects', 'filter']
            },
            'blog': {
                'priority': 4,
                'required': False,
                'components': ['articles', 'categories', 'sidebar']
            },
            'contact': {
                'priority': 2,
                'required': True,
                'components': ['form', 'info', 'map']
            },
            'testimonials': {
                'priority': 4,
                'required': False,
                'components': ['reviews', 'rating', 'client_logos']
            },
            'faq': {
                'priority': 5,
                'required': False,
                'components': ['questions', 'answers']
            },
            'pricing': {
                'priority': 4,
                'required': False,
                'components': ['plans', 'features', 'cta']
            }
        }

    def generate_structure(self, website_type: str, features: Dict) -> Dict[str, Any]:
        sections = ['home', 'about', 'contact']
        type_sections = {
            'portfolio': ['portfolio', 'services', 'testimonials'],
            'business': ['services', 'testimonials', 'pricing'],
            'blog': ['blog', 'newsletter', 'services'],
            'ecommerce': ['products', 'services', 'testimonials'],
            'landing': ['features', 'pricing', 'testimonials'],
            'general': ['services', 'testimonials']
        }
        extra = type_sections.get(website_type, ['services', 'testimonials'])
        for s in extra:
            if s not in sections:
                sections.append(s)
        for feature, data in features.items():
            if data['requested']:
                if feature == 'gallery' and 'portfolio' not in sections:
                    sections.append('portfolio')
                elif feature == 'testimonials' and 'testimonials' not in sections:
                    sections.append('testimonials')
                elif feature == 'pricing' and 'pricing' not in sections:
                    sections.append('pricing')
                elif feature == 'blog_posts' and 'blog' not in sections:
                    sections.append('blog')
                elif feature == 'newsletter' and 'newsletter' not in sections:
                    sections.append('newsletter')
        sections = list(dict.fromkeys(sections))
        sections = self._order_sections(sections)
        return {
            'sections': sections,
            'section_details': {
                section: self.section_templates.get(section, {})
                for section in sections
            }
        }

    def _order_sections(self, sections: List[str]) -> List[str]:
        ordered = []
        remaining = set(sections)
        for section in sorted(sections, key=lambda s: self.section_templates.get(s, {}).get('priority', 999)):
            if self.section_templates.get(section, {}).get('required', False):
                ordered.append(section)
                remaining.remove(section)
        for section in sorted(remaining, key=lambda s: self.section_templates.get(s, {}).get('priority', 999)):
            ordered.append(section)
        return ordered


class ContentExtractor:
    def __init__(self):
        pass

    def extract_all(self, text: str, website_type: str) -> Dict[str, Any]:
        text_lower = text.lower()
        content = {
            'business_name': self.extract_business_name(text, text_lower, website_type),
            'tagline': self.extract_tagline(text, text_lower),
            'services': self.extract_services(text, text_lower, website_type),
            'hero_description': self.extract_hero_description(text, text_lower, website_type),
            'has_cta': any(w in text_lower for w in ['contact', 'hire', 'book', 'sign up', 'get started', 'quote']),
            'color_preference': self.extract_color_preference(text_lower),
            'pages_mentioned': self.extract_pages(text_lower)
        }
        return content

    def extract_business_name(self, text: str, text_lower: str, website_type: str) -> str:
        patterns = [
            r'for\s+([A-Z][a-zA-Z0-9\'\&]+(?:\s+[A-Z][a-zA-Z0-9\'\&]+){0,4})',
            r'called\s+([A-Z][a-zA-Z0-9\'\&]+(?:\s+[A-Z][a-zA-Z0-9\'\&]+){0,4})',
            r'named\s+([A-Z][a-zA-Z0-9\'\&]+(?:\s+[A-Z][a-zA-Z0-9\'\&]+){0,4})',
        ]
        for pattern in patterns:
            m = re.search(pattern, text)
            if m:
                name = m.group(1).strip()
                if len(name) > 2:
                    return name
        type_names = {
            'portfolio': 'Creative Portfolio',
            'business': 'Our Business',
            'blog': 'The Blog',
            'ecommerce': 'Our Shop',
            'landing': 'Brand Launch',
            'general': 'My Website'
        }
        return type_names.get(website_type, 'My Website')

    def extract_tagline(self, text: str, text_lower: str) -> str:
        type_taglines = {
            'portfolio': 'Capturing Moments, Creating Art',
            'business': 'Empowering Your Success',
            'blog': 'Insights & Inspiration',
            'ecommerce': 'Discover Quality Products',
            'landing': 'Innovation Meets Design',
            'general': 'Welcome to Our World'
        }
        return type_taglines.get(''.join([k for k in type_taglines if k in text_lower]), 'Creating Beautiful Digital Experiences')

    def extract_hero_description(self, text: str, text_lower: str, website_type: str) -> str:
        sentences = [s.strip() for s in text.split('.') if len(s.strip()) > 20]
        if sentences:
            return sentences[0]
        type_descriptions = {
            'portfolio': 'Showcasing creative work with passion and dedication to deliver stunning visual experiences that captivate and inspire audiences worldwide.',
            'business': 'Delivering professional solutions with expertise and commitment to help businesses grow and succeed in the modern digital landscape.',
            'blog': 'Sharing knowledge, insights, and stories that inform, educate, and entertain our readers every single day.',
            'ecommerce': 'Offering quality products with exceptional service to provide the best shopping experience for our valued customers.',
            'landing': 'Introducing innovative solutions designed to transform the way you work, live, and connect with the world around you.',
            'general': 'Creating meaningful digital experiences that bring your vision to life with creativity and technical excellence.'
        }
        return type_descriptions.get(website_type, 'Creating amazing digital experiences tailored just for you.')

    def extract_services(self, text: str, text_lower: str, website_type: str = 'general') -> List[str]:
        service_keywords = {
            'Web Design': ['web design', 'website design', 'ui design', 'ux design', 'interface'],
            'Development': ['web development', 'app development', 'software', 'development'],
            'Photography': ['photography', 'photoshoot', 'photo session', 'portrait'],
            'Consulting': ['consulting', 'consultation', 'advisory', 'strategy'],
            'Marketing': ['marketing', 'seo', 'social media', 'advertising'],
            'Branding': ['branding', 'logo', 'identity', 'graphic design'],
            'Writing': ['writing', 'content', 'blog post', 'copywriting', 'editing'],
            'Training': ['training', 'coaching', 'tutoring', 'workshop', 'course'],
            'Support': ['support', 'maintenance', 'hosting', 'management'],
        }
        found_services = []
        for service, keywords in service_keywords.items():
            if any(kw in text_lower for kw in keywords):
                found_services.append(service)

        if not found_services:
            default_services = {
                'portfolio': ['Photography', 'Photo Editing', 'Print Albums', 'Digital Galleries'],
                'business': ['Consulting', 'Strategic Planning', 'Market Analysis', 'Growth Advisory'],
                'blog': ['Content Writing', 'Editing', 'Research', 'Storytelling'],
                'ecommerce': ['Product Sourcing', 'Order Fulfillment', 'Customer Support', 'Quality Assurance'],
                'landing': ['Product Design', 'User Research', 'Prototyping', 'Launch Strategy'],
                'general': ['Creative Design', 'Development', 'Consulting', 'Support']
            }
            found_services = default_services.get(website_type, default_services['general'])
        return found_services[:4]

    def extract_color_preference(self, text_lower: str) -> str:
        colors = {
            'blue': ['blue', 'navy', 'azure', 'ocean'],
            'green': ['green', 'emerald', 'forest', 'lime'],
            'red': ['red', 'crimson', 'ruby', 'maroon'],
            'purple': ['purple', 'violet', 'lavender', 'plum'],
            'gold': ['gold', 'yellow', 'amber', 'sunshine'],
            'pink': ['pink', 'rose', 'magenta', 'blush'],
            'orange': ['orange', 'coral', 'tangerine', 'peach'],
            'teal': ['teal', 'cyan', 'turquoise', 'aqua']
        }
        for color, keywords in colors.items():
            if any(kw in text_lower for kw in keywords):
                return color
        return ''

    def extract_pages(self, text_lower: str) -> List[str]:
        pages = []
        page_keywords = {
            'home': ['home', 'landing', 'main page'],
            'about': ['about', 'about us', 'our story', 'who we are'],
            'services': ['services', 'what we do', 'offerings'],
            'portfolio': ['portfolio', 'gallery', 'our work', 'projects', 'showcase'],
            'blog': ['blog', 'articles', 'news', 'posts'],
            'contact': ['contact', 'get in touch', 'reach us'],
            'faq': ['faq', 'questions', 'help'],
            'testimonials': ['testimonials', 'reviews', 'clients say'],
            'pricing': ['pricing', 'plans', 'packages', 'rates']
        }
        for page, keywords in page_keywords.items():
            if any(kw in text_lower for kw in keywords):
                pages.append(page)
        return pages


class WebsiteGeneratorModel:
    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or ModelConfig()
        self.type_predictor = WebsiteTypePredictor(self.config)
        self.style_predictor = StylePredictor(self.config)
        self.feature_detector = FeatureDetector(self.config)
        self.structure_generator = StructureGenerator()
        self.content_extractor = ContentExtractor()
        self.is_trained = False

    def train(self, texts: List[str], types: List[str], styles: List[str]) -> Dict[str, Any]:
        print("Training Website Generator Model")
        print("=" * 50)
        print("\nTraining Type Predictor...")
        type_results = self.type_predictor.train(texts, types)
        print("\nTraining Style Predictor...")
        style_results = self.style_predictor.train(texts, styles)
        self.is_trained = True
        return {
            'type_predictor': type_results,
            'style_predictor': style_results
        }

    def generate_website_plan(self, description: str) -> Dict[str, Any]:
        print(f"\nAnalyzing: {description[:100]}...")
        type_result = self.type_predictor.predict(description)
        website_type = type_result['type']
        print(f"Website Type: {website_type} (confidence: {type_result['confidence']:.2f})")
        style_result = self.style_predictor.predict(description)
        style = style_result['style']
        print(f"Style: {style} (confidence: {style_result['confidence']:.2f})")
        features = self.feature_detector.detect_features(description)
        requested_features = [f for f, data in features.items() if data['requested']]
        print(f"Features: {', '.join(requested_features) if requested_features else 'None'}")
        structure = self.structure_generator.generate_structure(website_type, features)
        content = self.content_extractor.extract_all(description, website_type)
        print(f"Business Name: {content['business_name']}")
        print(f"Services: {', '.join(content['services'][:3])}")
        plan = {
            'website_type': website_type,
            'type_confidence': type_result['confidence'],
            'type_probabilities': type_result['probabilities'],
            'style': style,
            'style_confidence': style_result['confidence'],
            'features': features,
            'requested_features': requested_features,
            'sections': structure['sections'],
            'section_details': structure['section_details'],
            'content': content
        }
        return plan

    def save_model(self, path: str = None):
        if path is None:
            path = os.path.join(self.config.model_dir, 'website_generator.pkl')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        model_data = {
            'type_predictor': self.type_predictor,
            'style_predictor': self.style_predictor,
            'config': self.config,
            'is_trained': self.is_trained
        }
        with open(path, 'wb') as f:
            pickle.dump(model_data, f)
        print(f"Model saved to {path}")

    def load_model(self, path: str = None):
        if path is None:
            path = os.path.join(self.config.model_dir, 'website_generator.pkl')
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
        self.type_predictor = model_data['type_predictor']
        self.style_predictor = model_data['style_predictor']
        self.config = model_data['config']
        self.is_trained = model_data['is_trained']
        if not hasattr(self, 'feature_detector'):
            self.feature_detector = FeatureDetector(self.config)
        if not hasattr(self, 'structure_generator'):
            self.structure_generator = StructureGenerator()
        if not hasattr(self, 'content_extractor'):
            self.content_extractor = ContentExtractor()
        print(f"Model loaded from {path}")

    def evaluate(self, texts: List[str], expected_types: List[str]) -> Dict[str, Any]:
        predictions = []
        for text in texts:
            result = self.type_predictor.predict(text)
            predictions.append(result['type'])
        accuracy = accuracy_score(expected_types, predictions)
        report = classification_report(expected_types, predictions, output_dict=True)
        return {
            'accuracy': accuracy,
            'classification_report': report,
            'predictions': predictions
        }


class ModelEvaluator:
    def __init__(self, model: WebsiteGeneratorModel):
        self.model = model

    def evaluate_all(self, texts: List[str], actual_types: List[str], actual_styles: List[str]) -> Dict:
        results = {
            'type_accuracy': 0,
            'style_accuracy': 0,
            'confidence_scores': [],
            'confusion_matrix': None,
            'per_class_metrics': {},
            'feature_detection': {}
        }
        type_preds = []
        for text in texts:
            result = self.model.type_predictor.predict(text)
            type_preds.append(result['type'])
            results['confidence_scores'].append(result['confidence'])
        results['type_accuracy'] = accuracy_score(actual_types, type_preds)
        results['confusion_matrix'] = confusion_matrix(actual_types, type_preds)
        results['per_class_metrics'] = classification_report(
            actual_types, type_preds, output_dict=True
        )
        return results


def create_training_data():
    samples = [
        ("Create a photography portfolio with gallery and contact form", "portfolio", "dark"),
        ("I need a creative portfolio to showcase my design work", "portfolio", "modern"),
        ("Artist portfolio with image gallery and about section", "portfolio", "vibrant"),
        ("Photography website with gallery and booking system", "portfolio", "light"),
        ("Design portfolio with project showcase and testimonials", "portfolio", "minimalist"),
        ("Wedding photography portfolio with dark theme and elegant gallery", "portfolio", "dark"),
        ("Architecture portfolio showcasing building designs and blueprints", "portfolio", "modern"),
        ("Fashion portfolio with lookbook and collection gallery", "portfolio", "vibrant"),
        ("Illustration portfolio with artwork showcase and prints shop", "portfolio", "light"),
        ("Interior design portfolio with before and after projects", "portfolio", "minimalist"),
        ("Professional business website for consulting services", "business", "professional"),
        ("Corporate website with services team and contact sections", "business", "modern"),
        ("Business website with features and pricing plans", "business", "light"),
        ("Company website with about us services and blog", "business", "professional"),
        ("Professional services website with portfolio", "business", "professional"),
        ("Law firm website with practice areas and attorney profiles", "business", "professional"),
        ("Real estate agency website with property listings", "business", "modern"),
        ("Restaurant website with menu reservations and location", "business", "light"),
        ("Dental clinic website with services and booking", "business", "professional"),
        ("Architect firm website with project portfolio", "business", "modern"),
        ("Personal blog with articles categories and comments", "blog", "light"),
        ("Technology blog with tutorials and newsletter", "blog", "modern"),
        ("Lifestyle blog with magazine layout and social sharing", "blog", "vibrant"),
        ("Food blog with recipes and cooking tips", "blog", "vibrant"),
        ("Travel blog with photos and travel guides", "blog", "light"),
        ("Fashion blog with style tips and lookbook posts", "blog", "vibrant"),
        ("Health and wellness blog with workout guides", "blog", "light"),
        ("Parenting blog with advice and family stories", "blog", "light"),
        ("DIY blog with craft tutorials and project guides", "blog", "vibrant"),
        ("Book review blog with recommendations and discussions", "blog", "minimalist"),
        ("Online store with product catalog and shopping cart", "ecommerce", "modern"),
        ("E-commerce site for clothing with categories and checkout", "ecommerce", "light"),
        ("Digital products store with downloads and user accounts", "ecommerce", "professional"),
        ("Handmade crafts shop with product gallery and checkout", "ecommerce", "vibrant"),
        ("Bookstore with search reviews and recommendations", "ecommerce", "dark"),
        ("Online jewelry store with product catalog and cart", "ecommerce", "dark"),
        ("Furniture ecommerce with categories and wishlist", "ecommerce", "modern"),
        ("Organic food store with delivery ordering system", "ecommerce", "light"),
        ("Electronics shop with product comparisons and reviews", "ecommerce", "professional"),
        ("Subscription box service with monthly plans", "ecommerce", "vibrant"),
        ("Product launch landing page with signup form", "landing", "vibrant"),
        ("Marketing campaign landing with video and CTA", "landing", "modern"),
        ("Email capture landing page with minimal design", "landing", "minimalist"),
        ("Event registration landing with countdown timer", "landing", "dark"),
        ("App download landing with features and testimonials", "landing", "light"),
        ("Webinar registration landing page with speaker info", "landing", "professional"),
        ("Course launch landing with curriculum and pricing", "landing", "modern"),
        ("Beta signup landing for new SaaS product", "landing", "minimalist"),
        ("Conference landing with schedule and speakers", "landing", "dark"),
        ("Crowdfunding campaign landing with rewards tiers", "landing", "vibrant"),
        ("Simple personal website with about and contact", "general", "minimalist"),
        ("One-page website for my project", "general", "modern"),
        ("Personal branding website", "general", "professional"),
        ("Small business website with basic information", "general", "light"),
        ("Portfolio-style personal website", "general", "dark"),
        ("Personal website with resume and work samples", "general", "minimalist"),
        ("Coming soon page for new project", "general", "modern"),
        ("Personal landing page with social links", "general", "professional"),
        ("Basic informational website for local service", "general", "light"),
        ("Personal page with blog and photography", "general", "dark")
    ]
    expanded_data = []
    for description, website_type, style in samples:
        expanded_data.append((description, website_type, style))
        prefixes = [
            "I want ", "Need a ", "Can you build ", "Create a ",
            "Looking for ", "Design a ", "Help me make "
        ]
        suffixes = [
            " with modern design", " that's responsive",
            " with clean layout", " with professional look",
            " that's user-friendly", " with great UX",
            " with smooth animations", " with custom branding"
        ]
        num_prefixes = min(4, len(prefixes))
        num_suffixes = min(4, len(suffixes))
        for pi in range(num_prefixes):
            for si in range(num_suffixes):
                pref = prefixes[pi]
                suff = suffixes[si]
                if pref.lower() not in description.lower()[:20] and suff.lower() not in description.lower():
                    expanded_data.append((
                        f"{pref}{description}{suff}",
                        website_type,
                        style
                    ))
    return expanded_data


if __name__ == "__main__":
    print("=" * 60)
    print("AI WEBSITE BUILDER - GENERATOR MODEL")
    print("DevAlpha Technologies - Internship Task 4")
    print("=" * 60)
    config = ModelConfig()
    os.makedirs(config.model_dir, exist_ok=True)
    os.makedirs(config.data_dir, exist_ok=True)
    os.makedirs(config.output_dir, exist_ok=True)
    model = WebsiteGeneratorModel(config)
    print("\nCreating training data...")
    training_data = create_training_data()
    texts = [d[0] for d in training_data]
    types = [d[1] for d in training_data]
    styles = [d[2] for d in training_data]
    print(f"Created {len(training_data)} training samples")
    results = model.train(texts, types, styles)
    print("\nTraining complete!")
    model.save_model()
    print("\n" + "=" * 60)
    print("TESTING PREDICTIONS")
    print("=" * 60)
    test_descriptions = [
        "I need a modern photography portfolio website with a dark theme, gallery section, and contact form. I want to showcase my wedding photography work and include client testimonials.",
        "Create a professional business website for my consulting firm. I need sections for services, about us, team members, and a contact form. Make it look corporate and clean.",
        "I want to start a food blog with recipe posts, categories, and a newsletter signup form. Design should be warm and inviting with lots of images.",
        "Build an e-commerce store selling handmade jewelry with product categories, shopping cart, and secure checkout. Need user accounts and product reviews.",
        "Simple landing page for my mobile app launch with features list, screenshots, and download buttons. Make it modern and conversion-focused."
    ]
    for i, desc in enumerate(test_descriptions, 1):
        print(f"\n{'='*50}")
        print(f"Test #{i}:")
        print(f"Description: {desc[:100]}...")
        print("-" * 50)
        plan = model.generate_website_plan(desc)
        print("\nGenerated Plan:")
        print(f"  Type: {plan['website_type']}")
        print(f"  Style: {plan['style']}")
        print(f"  Features: {', '.join(plan['requested_features']) if plan['requested_features'] else 'None'}")
        print(f"  Sections: {', '.join(plan['sections'])}")
        output_file = os.path.join(config.output_dir, f"plan_{i}.json")
        with open(output_file, 'w') as f:
            json.dump(plan, f, indent=2)
        print(f"  Plan saved to: {output_file}")
    print("\n" + "=" * 60)
    print("Model testing complete!")
    print("=" * 60)