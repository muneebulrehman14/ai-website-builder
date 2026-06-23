import requests, json, time, re, os, zipfile, io

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder:3b"
FEW_SHOT_PLAN = """Portfolio dark: {"business_name": "Sarah's Creative Studio", "style": "dark", "website_type": "portfolio", "tagline": "Capturing Moments That Matter", "services": ["Wedding Photography", "Portrait Sessions"], "hero_description": "Capturing life's most beautiful moments.", "sections": ["home", "about", "services", "portfolio", "contact"]}

Business professional: {"business_name": "McKinley Group", "style": "professional", "website_type": "business", "tagline": "Strategic Solutions", "services": ["Management Consulting", "Strategic Planning"], "hero_description": "Helping businesses grow.", "sections": ["home", "about", "services", "contact"]}"""

STYLE_PRESETS = {
    'dark': {
        'bg': '#0f172a', 'card': '#1e293b', 'text': '#f1f5f9', 'muted': '#94a3b8',
        'accent': '#3b82f6', 'secondary': '#10b981',
        'hero_bg': 'linear-gradient(135deg, #1e3a5f 0%, #0f172a 50%, #1a1a2e 100%)',
        'border': 'rgba(255,255,255,0.08)', 'card_shadow': '0 4px 24px rgba(0,0,0,0.3)'
    },
    'light': {
        'bg': '#f8fafc', 'card': '#ffffff', 'text': '#1e293b', 'muted': '#64748b',
        'accent': '#6366f1', 'secondary': '#06b6d4',
        'hero_bg': 'linear-gradient(135deg, #eef2ff 0%, #f8fafc 50%, #ecfeff 100%)',
        'border': '#e2e8f0', 'card_shadow': '0 4px 24px rgba(0,0,0,0.06)'
    },
    'vibrant': {
        'bg': '#fefce8', 'card': '#ffffff', 'text': '#1c1917', 'muted': '#78716c',
        'accent': '#e11d48', 'secondary': '#9333ea',
        'hero_bg': 'linear-gradient(135deg, #fff1f2 0%, #fefce8 50%, #faf5ff 100%)',
        'border': '#e5e7eb', 'card_shadow': '0 4px 24px rgba(0,0,0,0.07)'
    },
    'minimal': {
        'bg': '#ffffff', 'card': '#ffffff', 'text': '#171717', 'muted': '#737373',
        'accent': '#171717', 'secondary': '#525252',
        'hero_bg': 'linear-gradient(135deg, #ffffff 0%, #f5f5f5 100%)',
        'border': '#e5e5e5', 'card_shadow': '0 1px 3px rgba(0,0,0,0.08)'
    },
    'professional': {
        'bg': '#f0f9ff', 'card': '#ffffff', 'text': '#0c4a6e', 'muted': '#64748b',
        'accent': '#0284c7', 'secondary': '#059669',
        'hero_bg': 'linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 50%, #ecfdf5 100%)',
        'border': '#bae6fd', 'card_shadow': '0 4px 24px rgba(2,132,199,0.08)'
    },
    'modern': {
        'bg': '#faf5ff', 'card': '#ffffff', 'text': '#1e1b4b', 'muted': '#6366f1',
        'accent': '#7c3aed', 'secondary': '#db2777',
        'hero_bg': 'linear-gradient(135deg, #ede9fe 0%, #faf5ff 50%, #fdf2f8 100%)',
        'border': '#e9d5ff', 'card_shadow': '0 4px 24px rgba(124,58,237,0.08)'
    }
}

WEBSITE_IMAGES = {
    'portfolio': {
        'hero': 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1522071820081-009f0129c71c?w=600&h=500&fit=crop',
        'portfolio': [
            'https://images.unsplash.com/photo-1561070791-2526d30994b5?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1558618666-fcd25c85f82e?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1545235617-9465d2a55698?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1586717791821-3f44a563fa4c?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1499750310107-5fef28a66643?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1486312338219-ce68d2c6f44d?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1517694712202-14dd9538aa97?w=600&h=300&fit=crop',
        ],
    },
    'business': {
        'hero': 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=600&h=500&fit=crop',
        'portfolio': [
            'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1454165804606-c3d57bc86b40?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1542744173-8e7e53415bb0?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1560250097-0b93528c311a?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1580489944761-15a19d654956?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1552664730-d307ca884978?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1556761175-5973dc0f32e7?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=300&fit=crop',
        ],
    },
    'ecommerce': {
        'hero': 'https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=600&h=500&fit=crop',
        'products': [
            'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=400&fit=crop',
        ],
        'portfolio': [
            'https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1483985988355-763728e1935b?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1472851294608-062f824d29cc?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1560250097-0b93528c311a?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1580489944761-15a19d654956?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1441984904996-e0b6ba687e04?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=600&h=300&fit=crop',
        ],
    },
    'jewelry': {
        'hero': 'https://images.unsplash.com/photo-1515562141589-67f0d569b986?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1515562141589-67f0d569b986?w=600&h=500&fit=crop',
        'products': [
            'https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1611591437281-460bfbe1220a?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1602751584552-8ba73aad10e1?w=400&h=400&fit=crop',
        ],
        'portfolio': [
            'https://images.unsplash.com/photo-1515562141589-67f0d569b986?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1611591437281-460bfbe1220a?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1602751584552-8ba73aad10e1?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1603561591411-07134e71a2a9?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1573408301185-9146fe634ad0?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1580489944761-15a19d654956?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1515562141589-67f0d569b986?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1611591437281-460bfbe1220a?w=600&h=300&fit=crop',
        ],
    },
    'fashion': {
        'hero': 'https://images.unsplash.com/photo-1445205170230-053b83016050?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1445205170230-053b83016050?w=600&h=500&fit=crop',
        'products': [
            'https://images.unsplash.com/photo-1434389677669-e08b4cda3a8a?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1558171813-4c088753af8f?w=400&h=400&fit=crop',
        ],
        'portfolio': [
            'https://images.unsplash.com/photo-1445205170230-053b83016050?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1434389677669-e08b4cda3a8a?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1558171813-4c088753af8f?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1483985988355-763728e1935b?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1567401893414-76b7b1e5a7a5?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1445205170230-053b83016050?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1483985988355-763728e1935b?w=600&h=300&fit=crop',
        ],
    },
    'restaurant': {
        'hero': 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=600&h=500&fit=crop',
        'products': [
            'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=400&h=400&fit=crop',
            'https://images.unsplash.com/photo-1540189549336-e6e99c3679fe?w=400&h=400&fit=crop',
        ],
        'portfolio': [
            'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1414235077428-338989a2e8c0?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1544025162-d76694265947?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1482049016688-2d3e1b311543?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1577219491135-ce391730fb2c?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1581299894007-aaa50297cf16?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1583394293214-28ez1c9f18b8?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1595273670150-bd0c3c392e46?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1512917774080-9991f1c4c750?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=600&h=300&fit=crop',
        ],
    },
    'technology': {
        'hero': 'https://images.unsplash.com/photo-1518770660439-4636190af475?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1518770660439-4636190af475?w=600&h=500&fit=crop',
        'portfolio': [
            'https://images.unsplash.com/photo-1518770660439-4636190af475?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1461749280684-dccba630e2f6?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1504639725590-34d0984388bd?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1531297484001-80022131f5a1?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1550751827-4bd374c3f58b?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1518770660439-4636190af475?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1461749280684-dccba630e2f6?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=600&h=300&fit=crop',
        ],
    },
    'health': {
        'hero': 'https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=600&h=500&fit=crop',
        'portfolio': [
            'https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1551076805-e1869033e561?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1579684385127-1ef15d508118?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1581093458791-9d42e3c7e117?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1538108149393-fbbd81895907?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1537368910025-700350fe46c7?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1594824476967-48c8b964ac31?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1576091160550-2173dba999ef?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1505751172876-fa1923c5c528?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1579684385127-1ef15d508118?w=600&h=300&fit=crop',
        ],
    },
    'education': {
        'hero': 'https://images.unsplash.com/photo-1523050854058-8df90110c8f1?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1523050854058-8df90110c8f1?w=600&h=500&fit=crop',
        'portfolio': [
            'https://images.unsplash.com/photo-1523050854058-8df90110c8f1?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1509062522246-3755977927d7?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1503676260728-1c00da094a0b?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1427504494785-3a9ca7044f45?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1488190211105-8b0e65b80b4e?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1503676260728-1c00da094a0b?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1427504494785-3a9ca7044f45?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=600&h=300&fit=crop',
        ],
    },
    'fitness': {
        'hero': 'https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=600&h=500&fit=crop',
        'portfolio': [
            'https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1571019614242-c5c5dee9f50b?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1574680096145-d05b474e2155?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1518611012118-696072aa579a?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1567013127542-490d757e51fc?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1550345332-09e3ac987658?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1594381898411-846e7d193883?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1571019614242-c5c5dee9f50b?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=600&h=300&fit=crop',
        ],
    },
    'default': {
        'hero': 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=800&h=600&fit=crop',
        'about': 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=600&h=500&fit=crop',
        'portfolio': [
            'https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1454165804606-c3d57bc86b40?w=600&h=400&fit=crop',
            'https://images.unsplash.com/photo-1542744173-8e7e53415bb0?w=600&h=400&fit=crop',
        ],
        'team': [
            'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop',
            'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop',
        ],
        'blog': [
            'https://images.unsplash.com/photo-1504384308090-c894fdcc538d?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=300&fit=crop',
            'https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=300&fit=crop',
        ],
    },
}


def _get_images(website_type: str, plan: dict = None) -> dict:
    """Get curated images for a website type, falling back to default.
    Checks business_name, tagline, description for keyword matches."""
    wtype = (website_type or '').lower().strip().replace('_', '').replace('-', '').replace(' ', '')
    ALIASES = {
        'techstartup': 'technology', 'saas': 'technology', 'software': 'technology',
        'app': 'technology', 'startup': 'technology', 'ai': 'technology', 'tech': 'technology',
        'photography': 'portfolio', 'creative': 'portfolio', 'design': 'portfolio',
        'freelance': 'portfolio', 'personal': 'portfolio', 'agency': 'portfolio',
        'studio': 'portfolio', 'artist': 'portfolio',
        'shop': 'ecommerce', 'store': 'ecommerce', 'retail': 'ecommerce', 'marketplace': 'ecommerce',
        'food': 'restaurant', 'cafe': 'restaurant', 'dining': 'restaurant', 'bakery': 'restaurant',
        'bar': 'restaurant', 'pizza': 'restaurant', 'coffee': 'restaurant',
        'clinic': 'health', 'hospital': 'health', 'medical': 'health', 'wellness': 'health',
        'spa': 'health', 'therapy': 'health', 'dental': 'health', 'doctor': 'health',
        'school': 'education', 'university': 'education', 'learning': 'education', 'course': 'education',
        'training': 'education', 'tutor': 'education', 'academy': 'education',
        'gym': 'fitness', 'yoga': 'fitness', 'crossfit': 'fitness', 'sports': 'fitness',
        'trainer': 'fitness', 'workout': 'fitness', 'exercise': 'fitness',
        'blog': 'default', 'news': 'default', 'magazine': 'default', 'media': 'default',
        'realstate': 'business', 'realestate': 'business', 'finance': 'business',
        'consulting': 'business', 'marketing': 'business', 'accounting': 'business',
        'legal': 'business', 'insurance': 'business',
        'travel': 'default', 'hotel': 'default', 'tourism': 'default',
        'nonprofit': 'default', 'charity': 'default', 'church': 'default',
        'wedding': 'portfolio', 'event': 'portfolio', 'party': 'portfolio',
        'jewelry': 'jewelry', 'jewellery': 'jewelry', 'gems': 'jewelry', 'diamonds': 'jewelry',
        'fashion': 'fashion', 'clothing': 'fashion', 'apparel': 'fashion', 'wear': 'fashion',
    }

    # Check keywords in the full plan text for better matching
    if plan:
        all_text = ' '.join([
            str(plan.get('business_name', '')),
            str(plan.get('tagline', '')),
            str(plan.get('hero_description', '')),
            str(plan.get('website_type', '')),
        ]).lower()
        KEYWORD_MAP = [
            (['jewel', 'ring', 'necklace', 'bracelet', 'gold', 'silver', 'diamond', 'gem', 'precious'], 'jewelry'),
            (['fashion', 'clothing', 'apparel', 'wear', 'dress', 'outfit', 'style', 'boutique', 'cloth'], 'fashion'),
            (['restaurant', 'food', 'dining', 'cuisine', 'meal', 'chef', 'kitchen', 'menu', 'cafe', 'bakery', 'pizza', 'coffee'], 'restaurant'),
            (['fitness', 'gym', 'workout', 'exercise', 'training', 'yoga', 'sport', 'health', 'muscle'], 'fitness'),
            (['tech', 'software', 'saas', 'app', 'ai', 'code', 'digital', 'cloud', 'data', 'cyber'], 'technology'),
            (['beauty', 'cosmetic', 'makeup', 'skincare', 'hair', 'salon', 'spa'], 'health'),
            (['school', 'education', 'learn', 'course', 'university', 'student', 'teach', 'academy'], 'education'),
            (['photo', 'video', 'film', 'camera', 'studio', 'creative', 'design', 'portfolio'], 'portfolio'),
            (['shop', 'store', 'product', 'sell', 'buy', 'price', 'cart', 'ecommerce', 'retail'], 'ecommerce'),
            (['real estate', 'property', 'home', 'house', 'rent', 'mortgage'], 'business'),
        ]
        for keywords, img_type in KEYWORD_MAP:
            if any(kw in all_text for kw in keywords):
                if img_type in WEBSITE_IMAGES:
                    return WEBSITE_IMAGES[img_type]

    if wtype in WEBSITE_IMAGES:
        return WEBSITE_IMAGES[wtype]
    if wtype in ALIASES:
        return WEBSITE_IMAGES.get(ALIASES[wtype], WEBSITE_IMAGES['default'])
    for key in WEBSITE_IMAGES:
        if key in wtype or wtype in key:
            return WEBSITE_IMAGES[key]
    for key, alias in ALIASES.items():
        if key in wtype or wtype in key:
            return WEBSITE_IMAGES.get(alias, WEBSITE_IMAGES['default'])
    return WEBSITE_IMAGES['default']


def _call(prompt, max_tokens=500, timeout=120, temp=0.2):
    r = requests.post(OLLAMA_URL, json={
        'model': MODEL, 'prompt': prompt, 'stream': False,
        'options': {'num_predict': max_tokens, 'temperature': temp}
    }, timeout=timeout)
    return r.json()['response']


def _strip_code(text: str) -> str:
    if '```json' in text: text = text.split('```json')[1].split('```')[0].strip()
    elif '```html' in text: text = text.split('```html')[1].split('```')[0].strip()
    elif '```css' in text: text = text.split('```css')[1].split('```')[0].strip()
    elif '```' in text: text = text.split('```')[1].split('```')[0].strip()
    return text.strip()


def _repair_json(text: str) -> str:
    """Try to repair truncated JSON by finding the last complete structure."""
    text = text.strip()
    start = text.find('{')
    if start < 0:
        raise ValueError("No JSON object found")
    text = text[start:]

    depth = 0
    for i, ch in enumerate(text):
        if ch == '{': depth += 1
        elif ch == '}': depth -= 1
        if depth == 0:
            return text[:i+1]
    if depth > 0:
        lines = text.rstrip('\n').rstrip().split('\n')
        if lines:
            lines = lines[:-1]
        text = '\n'.join(lines) + '\n}'
    return text


def _normalize_sections(parsed: dict) -> dict:
    """Normalize sections from [{name:..},..] to ["home",..]."""
    if 'sections' in parsed and isinstance(parsed['sections'], list):
        if parsed['sections'] and isinstance(parsed['sections'][0], dict):
            parsed['sections'] = [s.get('name', 'section') for s in parsed['sections'] if isinstance(s, dict)]
    return parsed


def generate_plan(description: str) -> dict:
    prompt = f"""{FEW_SHOT_PLAN}

{description}

Output ONLY a JSON object with: business_name, style, website_type, tagline, services (array), hero_description, sections (array of strings from: home, about, services, portfolio, contact, testimonials, products, pricing, team, faq, blog, stats, features, newsletter, login, register). No other text."""
    text = _call(prompt, max_tokens=350, timeout=120, temp=0.1)
    text = _strip_code(text)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        text = _repair_json(text)
        try:
            parsed = json.loads(text)
        except:
            return {
                "business_name": "My Website",
                "style": "modern",
                "website_type": "general",
                "tagline": "Welcome",
                "services": ["Service"],
                "hero_description": "Welcome to our website.",
                "sections": ["home", "about", "contact"]
            }

    plan = _normalize_sections(parsed)
    plan['style'] = _sanitize_style(plan.get('style', 'modern'))
    return plan


def _sanitize_style(style: str) -> str:
    """Sanitize LLM style output to a valid preset key."""
    s = style.strip().lower().replace(' ', '').replace('-', '').replace('_', '')
    VALID = {'dark': 'dark', 'light': 'light', 'vibrant': 'vibrant', 'minimalist': 'minimal',
             'minimal': 'minimal', 'professional': 'professional', 'modern': 'modern'}
    if s in VALID:
        return VALID[s]
    for key, val in VALID.items():
        if key in s or s in key:
            return val
    return 'modern'


def generate_css_theme(plan: dict) -> str:
    biz = plan.get('business_name', 'Website')
    style = plan.get('style', 'modern')
    colors = STYLE_PRESETS.get(style, STYLE_PRESETS['modern'])
    services = plan.get('services', [])
    sections = plan.get('sections', [])

    prompt = f"""Generate UNIQUE, professional CSS for a website. Make it look like a premium custom-designed site, not a template.

BUSINESS: {biz}
STYLE: {style}
BASE COLORS: bg={colors['bg']}, text={colors['text']}, accent={colors['accent']}, secondary={colors['secondary']}
SECTIONS: {', '.join(sections)}
SERVICES: {', '.join(services)}

CSS REQUIREMENTS:
1. CSS custom properties on :root for colors, fonts, spacing
2. Google Fonts @import (Inter, Playfair Display, or Poppins)
3. Fixed navbar with backdrop-filter blur, scrolled state
4. Hamburger menu button (3 white span lines), visible only on mobile
5. Full-viewport hero section with gradient/pattern background using the base colors
6. Section headings with decorative underline or accent
7. Service cards with hover lift (transform: translateY), shadow transitions
8. Contact form inputs with focus glow effect
9. Footer with subtle top border
10. Smooth scroll on html
11. Fade-in-up animation keyframes for IntersectionObserver
12. Glassmorphism effects on cards (.glass class)
13. Responsive grid: 3 cols desktop, 2 tablet, 1 mobile
14. Custom scrollbar styling
15. Button with gradient background, hover scale effect
16. Nav links with underline hover effect

Use the base colors creatively but don't just fill them verbatim - create gradients, transparencies, and combinations that look unique and professional.

Return ONLY the CSS code, no explanations, no markdown."""
    text = _call(prompt, max_tokens=600, timeout=180, temp=0.3)
    return _strip_code(text)


def _build_html_parts(plan: dict, custom_css: str = None):
    """Return (html_body, css_str, js_str) for the given plan."""
    biz = plan.get('business_name', 'My Website')
    tagline = plan.get('tagline', 'Welcome')
    hero = plan.get('hero_description', 'Welcome to our website.')
    services = plan.get('services', ['Service'])
    wtype = plan.get('website_type', 'general')
    style_name = plan.get('style', 'modern')
    colors = STYLE_PRESETS.get(style_name, STYLE_PRESETS['modern'])
    sections = plan.get('sections', ['home', 'about', 'contact'])
    imgs = _get_images(wtype, plan)

    SERVICE_ICONS = ['✦', '◆', '⬡', '◇', '△', '⬢', '◈', '⬥', '▼', '●']
    TEAM_NAMES = ['Alex Morgan', 'Jordan Lee', 'Casey Kim', 'Riley Chen']
    TEAM_ROLES = ['Founder & CEO', 'Creative Director', 'Lead Designer', 'Head of Marketing']

    biz_seed = re.sub(r'[^a-zA-Z0-9]', '', biz.lower())[:12] or 'website'

    section_content = {
        'home': '',
        'about': f'''<section id="about" class="section fade-in"><div class="container"><h2 class="section-title">About Us</h2><div class="about-grid"><div class="about-image"><img src="{imgs.get('about', 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=600&h=500&fit=crop')}" alt="About {biz}"></div><div class="about-content"><h3 class="about-subtitle">{tagline}</h3><p>{hero} We are passionate about delivering exceptional results for our clients. Our team combines creativity with technical expertise to build solutions that make a real impact.</p><p>Founded with a vision to transform ideas into reality, we pride ourselves on quality, innovation, and a client-first approach that sets us apart.</p><div class="about-stats"><div class="stat-item"><span class="stat-number" data-target="150">0</span><span class="stat-label">Projects Completed</span></div><div class="stat-item"><span class="stat-number" data-target="98">0</span><span class="stat-suffix">%</span><span class="stat-label">Client Satisfaction</span></div><div class="stat-item"><span class="stat-number" data-target="12">0</span><span class="stat-suffix">+</span><span class="stat-label">Years Experience</span></div><div class="stat-item"><span class="stat-number" data-target="50">0</span><span class="stat-suffix">+</span><span class="stat-label">Team Members</span></div></div></div></div></div></section>''',
        'services': f'''<section id="services" class="section fade-in"><div class="container"><h2 class="section-title">Our Services</h2><div class="services-grid">{"".join(f'<div class="service-card glass"><div class="service-icon">{SERVICE_ICONS[i % len(SERVICE_ICONS)]}</div><h3>{s}</h3><p>We deliver premium {s.lower()} solutions crafted to elevate your brand and drive measurable results. Our approach combines industry best practices with innovative strategies to ensure your success in a competitive landscape.</p><a href="#contact" class="service-link">Learn More →</a></div>' for i, s in enumerate(services))}</div></div></section>''',
        'portfolio': f'''<section id="portfolio" class="section fade-in"><div class="container"><h2 class="section-title">Our Work</h2><div class="portfolio-grid">{''.join(f'<div class="portfolio-item"><div class="portfolio-overlay"><span class="portfolio-title">Project {i+1}</span></div><img src="{imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop'])[i % len(imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop']))]}" alt="Project {i+1}" loading="lazy"></div>' for i in range(6))}</div></div></section>''',
        'testimonials': f'''<section id="testimonials" class="section fade-in"><div class="container"><h2 class="section-title">What Clients Say</h2><div class="testimonials-grid"><div class="testimonial-card glass"><div class="testimonial-stars">★★★★★</div><p class="testimonial-quote">"{biz} transformed our digital presence completely. Their attention to detail and creative vision exceeded all our expectations. We saw a 40% increase in engagement within the first month."</p><div class="testimonial-author"><img src="https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=80&h=80&fit=crop" alt="Sarah Mitchell" class="testimonial-avatar"><div><span class="testimonial-name">Sarah Mitchell</span><span class="testimonial-role">CEO, TechVentures</span></div></div></div><div class="testimonial-card glass"><div class="testimonial-stars">★★★★★</div><p class="testimonial-quote">"Working with this team was an absolute pleasure. They understood our vision from day one and delivered a product that perfectly captures our brand identity. Highly professional and responsive."</p><div class="testimonial-author"><img src="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=80&h=80&fit=crop" alt="Michael Chen" class="testimonial-avatar"><div><span class="testimonial-name">Michael Chen</span><span class="testimonial-role">Director, Innovate Labs</span></div></div></div><div class="testimonial-card glass"><div class="testimonial-stars">★★★★★</div><p class="testimonial-quote">"The quality of work and level of expertise is unmatched. They went above and beyond to ensure every detail was perfect. Our conversion rates have never been better."</p><div class="testimonial-author"><img src="https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=80&h=80&fit=crop" alt="Emily Rodriguez" class="testimonial-avatar"><div><span class="testimonial-name">Emily Rodriguez</span><span class="testimonial-role">Marketing Lead, Bloom Co</span></div></div></div></div></div></section>''',
        'contact': f'''<section id="contact" class="section fade-in"><div class="container"><h2 class="section-title">Get In Touch</h2><div class="contact-grid"><div class="contact-info"><div class="contact-info-item"><span class="contact-icon">📍</span><div><h4>Address</h4><p>123 Innovation Street, Suite 100<br>San Francisco, CA 94102</p></div></div><div class="contact-info-item"><span class="contact-icon">📧</span><div><h4>Email</h4><p>hello@{biz.lower().replace(' ', '')}.com<br>support@{biz.lower().replace(' ', '')}.com</p></div></div><div class="contact-info-item"><span class="contact-icon">📞</span><div><h4>Phone</h4><p>+1 (555) 123-4567<br>Mon-Fri 9am-6pm PST</p></div></div></div><form id="contactForm" class="contact-form"><div class="form-row"><input type="text" id="formName" placeholder="Your Name" required><input type="email" id="formEmail" placeholder="Your Email" required></div><textarea id="formMessage" placeholder="Your Message" rows="5" required></textarea><button type="submit" class="btn">Send Message</button></form></div></div></section>''',
        'newsletter': '''<section id="newsletter" class="section fade-in"><div class="newsletter-wrapper"><div class="container"><h2 class="section-title">Stay Updated</h2><p class="newsletter-text">Subscribe to our newsletter for the latest updates, tips, and exclusive offers delivered straight to your inbox.</p><form class="newsletter-form" onsubmit="event.preventDefault();handleNewsletter(event)"><input type="email" placeholder="Enter your email address" required><button type="submit" class="btn">Subscribe</button></form></div></div></section>''',
        'products': f'''<section id="products" class="section fade-in"><div class="container"><h2 class="section-title">Our Products</h2><div class="products-grid">{"".join(f'<div class="product-card glass"><div class="product-badge">New</div><img src="{imgs.get('products', ['https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop','https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop','https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=400&fit=crop'])[i % len(imgs.get('products', ['https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop','https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop','https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=400&fit=crop']))]}" alt="{services[i] if i < len(services) else "Product " + str(i+1)}" loading="lazy"><h3>{services[i] if i < len(services) else "Premium Product " + str(i+1)}</h3><p class="product-price">${29 + i * 20}</p><button class="btn btn-sm">Add to Cart</button></div>' for i in range(min(3, max(len(services), 3))))}</div></div></section>''',
        'pricing': f'''<section id="pricing" class="section fade-in"><div class="container"><h2 class="section-title">Pricing</h2><div class="pricing-grid"><div class="pricing-card glass"><span class="pricing-tier">Starter</span><div class="pricing-price"><span class="price-amount">$29</span><span class="price-period">/month</span></div><ul class="pricing-features"><li>✓ 5 Projects</li><li>✓ Basic Analytics</li><li>✓ Email Support</li><li>✓ 10GB Storage</li></ul><button class="btn btn-outline">Get Started</button></div><div class="pricing-card glass featured"><div class="pricing-badge">Most Popular</div><span class="pricing-tier">Professional</span><div class="pricing-price"><span class="price-amount">$79</span><span class="price-period">/month</span></div><ul class="pricing-features"><li>✓ Unlimited Projects</li><li>✓ Advanced Analytics</li><li>✓ Priority Support</li><li>✓ 100GB Storage</li><li>✓ Custom Domain</li></ul><button class="btn">Get Started</button></div><div class="pricing-card glass"><span class="pricing-tier">Enterprise</span><div class="pricing-price"><span class="price-amount">$199</span><span class="price-period">/month</span></div><ul class="pricing-features"><li>✓ Everything in Pro</li><li>✓ Dedicated Manager</li><li>✓ SLA Guarantee</li><li>✓ Unlimited Storage</li><li>✓ API Access</li></ul><button class="btn btn-outline">Contact Sales</button></div></div></div></section>''',
        'team': f'''<section id="team" class="section fade-in"><div class="container"><h2 class="section-title">Meet Our Team</h2><div class="team-grid">{"".join(f'<div class="team-card glass"><img src="{imgs.get('team', ['https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop'])[i % len(imgs.get('team', ['https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop']))]}" alt="{TEAM_NAMES[i]}" class="team-photo"><h3>{TEAM_NAMES[i]}</h3><span class="team-role">{TEAM_ROLES[i]}</span><div class="team-social"><a href="#">𝕏</a><a href="#">in</a><a href="#">📧</a></div></div>' for i in range(4))}</div></div></section>''',
        'faq': '''<section id="faq" class="section fade-in"><div class="container"><h2 class="section-title">Frequently Asked Questions</h2><div class="faq-list"><div class="faq-item"><button class="faq-question" onclick="this.parentElement.classList.toggle('active')"><span>What services do you offer?</span><span class="faq-toggle">+</span></button><div class="faq-answer"><p>We offer a comprehensive range of services including web design, development, branding, digital marketing, and ongoing support. Each service is tailored to meet your specific business needs and goals.</p></div></div><div class="faq-item"><button class="faq-question" onclick="this.parentElement.classList.toggle('active')"><span>How long does a typical project take?</span><span class="faq-toggle">+</span></button><div class="faq-answer"><p>Project timelines vary based on scope and complexity. A standard website takes 4-6 weeks from concept to launch. Larger projects with custom features may take 8-12 weeks. We provide detailed timelines during our initial consultation.</p></div></div><div class="faq-item"><button class="faq-question" onclick="this.parentElement.classList.toggle('active')"><span>What is your pricing structure?</span><span class="faq-toggle">+</span></button><div class="faq-answer"><p>We offer flexible pricing options to suit different budgets and needs. Our projects start at $2,500 for basic websites. We provide transparent quotes with no hidden fees. Payment plans are available for larger projects.</p></div></div><div class="faq-item"><button class="faq-question" onclick="this.parentElement.classList.toggle('active')"><span>Do you provide ongoing support?</span><span class="faq-toggle">+</span></button><div class="faq-answer"><p>Absolutely! We offer maintenance and support packages that include regular updates, security monitoring, performance optimization, and technical assistance. Our team is always available to help with any issues that arise.</p></div></div></div></div></section>''',
        'blog': f'''<section id="blog" class="section fade-in"><div class="container"><h2 class="section-title">Latest Blog Posts</h2><div class="blog-grid">{"".join(f'''<article class="blog-card glass"><div class="blog-image"><img src="{imgs.get('blog', ['https://images.unsplash.com/photo-1499750310107-5fef28a66643?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1486312338219-ce68d2c6f44d?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1517694712202-14dd9538aa97?w=600&h=400&fit=crop'])[i % len(imgs.get('blog', ['https://images.unsplash.com/photo-1499750310107-5fef28a66643?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1486312338219-ce68d2c6f44d?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1517694712202-14dd9538aa97?w=600&h=400&fit=crop']))]}" alt="Blog Post {i+1}" loading="lazy"><span class="blog-tag">{"Design" if i == 0 else "Development" if i == 1 else "Marketing"}</span></div><div class="blog-content"><h3>{"Top Design Trends for 2026" if i == 0 else "Building Scalable Web Applications" if i == 1 else "Digital Marketing Strategies That Work"}</h3><p class="blog-excerpt">{"Discover the latest design trends that are shaping the digital landscape and how to incorporate them into your projects." if i == 0 else "Learn the essential patterns and practices for building applications that scale effortlessly." if i == 1 else "Explore proven marketing strategies that drive engagement and deliver measurable results."}</p><a href="#" class="blog-link">Read More →</a></div></article>''' for i in range(3))}</div></div></section>''',
        'stats': '''<section id="stats" class="section fade-in"><div class="container"><div class="stats-bar"><div class="stat-block"><span class="stat-number-lg" data-target="250">0</span><span class="stat-suffix-lg">+</span><span class="stat-text">Projects Delivered</span></div><div class="stat-block"><span class="stat-number-lg" data-target="98">0</span><span class="stat-suffix-lg">%</span><span class="stat-text">Client Satisfaction</span></div><div class="stat-block"><span class="stat-number-lg" data-target="15">0</span><span class="stat-suffix-lg">+</span><span class="stat-text">Years Experience</span></div><div class="stat-block"><span class="stat-number-lg" data-target="50">0</span><span class="stat-suffix-lg">+</span><span class="stat-text">Team Members</span></div></div></div></section>''',
        'features': '''<section id="features" class="section fade-in"><div class="container"><h2 class="section-title">Why Choose Us</h2><div class="features-grid"><div class="feature-item glass"><span class="feature-icon">⚡</span><h3>Lightning Fast</h3><p>Optimized performance ensures your website loads in under 2 seconds, keeping users engaged.</p></div><div class="feature-item glass"><span class="feature-icon">🎨</span><h3>Stunning Design</h3><p>Beautiful, modern interfaces crafted with attention to every pixel and interaction detail.</p></div><div class="feature-item glass"><span class="feature-icon">📱</span><h3>Fully Responsive</h3><p>Seamless experience across all devices - desktop, tablet, and mobile screens.</p></div><div class="feature-item glass"><span class="feature-icon">🔒</span><h3>Secure</h3><p>Enterprise-grade security with SSL encryption and regular security audits.</p></div><div class="feature-item glass"><span class="feature-icon">🔧</span><h3>Easy to Customize</h3><p>Flexible architecture that allows you to make changes without touching a single line of code.</p></div><div class="feature-item glass"><span class="feature-icon">💬</span><h3>24/7 Support</h3><p>Our dedicated team is always available to help you with any questions or issues.</p></div></div></div></section>''',
        'login': '''<section id="login" class="section fade-in"><div class="container"><div class="auth-card glass"><h2>Welcome Back</h2><p class="auth-subtitle">Sign in to your account</p><form id="loginForm" class="auth-form"><input type="email" placeholder="Email address" required><input type="password" placeholder="Password" required><div class="auth-options"><label class="checkbox-label"><input type="checkbox" checked> <span>Remember me</span></label><a href="#" class="auth-link">Forgot password?</a></div><button type="submit" class="btn auth-btn">Sign In</button></form><p class="auth-footer">Don't have an account? <a href="#register" class="auth-link">Create Account</a></p></div></div></section>''',
        'register': '''<section id="register" class="section fade-in"><div class="container"><div class="auth-card glass"><h2>Create Account</h2><p class="auth-subtitle">Get started with your free account</p><form id="registerForm" class="auth-form"><input type="text" placeholder="Full name" required><input type="email" placeholder="Email address" required><input type="password" placeholder="Password" required><input type="password" placeholder="Confirm password" required><label class="checkbox-label"><input type="checkbox" required> <span>I agree to the <a href="#" class="auth-link">Terms of Service</a> and <a href="#" class="auth-link">Privacy Policy</a></span></label><button type="submit" class="btn auth-btn">Create Account</button></form><p class="auth-footer">Already have an account? <a href="#login" class="auth-link">Sign In</a></p></div></div></section>''',
    }

    nav_links = ''.join(f'<a href="#{s}" onclick="closeNav()">{s.title()}</a>' for s in sections if s != 'home')
    sections_html = ''.join(section_content.get(s, '') for s in sections)

    accent_rgb = f"{int(colors['accent'][1:3],16)},{int(colors['accent'][3:5],16)},{int(colors['accent'][5:7],16)}"
    bg_rgb = f"{int(colors['bg'][1:3],16)},{int(colors['bg'][3:5],16)},{int(colors['bg'][5:7],16)}"
    card_rgb = f"{int(colors['card'][1:3],16)},{int(colors['card'][3:5],16)},{int(colors['card'][5:7],16)}"

    default_css = f'''
*{{margin:0;padding:0;box-sizing:border-box}}
:root{{--accent-rgb:{accent_rgb};--bg-rgb:{bg_rgb};--card-rgb:{card_rgb};--bg:{colors['bg']};--card:{colors['card']};--text:{colors['text']};--muted:{colors['muted']};--accent:{colors['accent']};--secondary:{colors['secondary']};--hero-bg:{colors['hero_bg']};--border:{colors['border']};--card-shadow:{colors['card_shadow']};--gradient:linear-gradient(135deg,{colors['accent']},{colors['secondary']})}}
body{{font-family:'Inter',sans-serif;background:var(--bg);color:var(--text);line-height:1.7}}
.container{{max-width:1140px;margin:0 auto;padding:0 24px}}
html{{scroll-behavior:smooth}}

/* Custom Scrollbar */
::-webkit-scrollbar{{width:8px}}
::-webkit-scrollbar-track{{background:var(--bg)}}
::-webkit-scrollbar-thumb{{background:var(--accent);border-radius:4px}}
::-webkit-scrollbar-thumb:hover{{background:var(--secondary)}}

/* Nav */
nav{{position:fixed;top:0;left:0;right:0;z-index:1000;padding:18px 0;transition:.3s;background:{colors['bg']};border-bottom:1px solid var(--border)}}
nav.scrolled{{padding:10px 0;background:var(--bg);box-shadow:0 2px 20px rgba(0,0,0,0.06)}}
.nav-inner{{display:flex;justify-content:space-between;align-items:center}}
.logo{{font-size:24px;font-weight:800;background:var(--gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;text-decoration:none}}
.nav-links a{{color:var(--text);text-decoration:none;font-size:14px;font-weight:500;padding:8px 16px;border-radius:8px;transition:.3s cubic-bezier(.4,0,.2,1)}}
.nav-links a:hover{{background:rgba({accent_rgb},0.08);color:var(--accent)}}
.hamburger{{display:none;flex-direction:column;gap:5px;cursor:pointer;background:none;border:none;padding:4px}}
.hamburger span{{width:28px;height:2px;background:var(--text);border-radius:2px;transition:.3s cubic-bezier(.4,0,.2,1)}}
.hamburger.active span:nth-child(1){{transform:translateY(7px) rotate(45deg)}}
.hamburger.active span:nth-child(2){{opacity:0}}
.hamburger.active span:nth-child(3){{transform:translateY(-7px) rotate(-45deg)}}

/* Hero */
.hero{{min-height:100vh;display:flex;align-items:center;padding:120px 24px 80px;background:var(--hero-bg);position:relative;overflow:hidden}}
.hero .container{{display:grid;grid-template-columns:1fr 1fr;gap:48px;align-items:center;width:100%}}
.hero-content{{z-index:1}}
.hero-image{{display:flex;justify-content:center;align-items:center;z-index:1}}
.hero-image img{{max-width:100%;max-height:500px;object-fit:cover;border-radius:20px;box-shadow:0 20px 60px rgba(0,0,0,0.12);border:4px solid var(--card)}}
.hero .tagline{{font-size:16px;color:var(--accent);font-weight:600;margin-bottom:8px;text-transform:uppercase;letter-spacing:2px}}
.hero h1{{font-size:clamp(36px,5vw,56px);font-weight:800;line-height:1.1;margin-bottom:16px;color:var(--text)}}
.hero p{{font-size:clamp(14px,2vw,18px);color:var(--muted);max-width:520px;margin-bottom:32px;line-height:1.7}}

/* Buttons */
.btn{{display:inline-flex;align-items:center;gap:8px;padding:14px 32px;background:var(--gradient);color:#fff;text-decoration:none;border-radius:12px;font-weight:700;font-size:15px;border:none;cursor:pointer;transition:.3s cubic-bezier(.4,0,.2,1)}}
.btn:hover{{transform:translateY(-2px);box-shadow:0 8px 32px rgba({accent_rgb},0.25)}}
.btn-outline{{background:var(--card);border:2px solid var(--border);color:var(--text)}}
.btn-outline:hover{{border-color:var(--accent);color:var(--accent);box-shadow:0 8px 32px rgba({accent_rgb},0.1)}}
.btn-sm{{padding:10px 20px;font-size:13px}}

/* Sections */
.section{{padding:100px 0}}
.section-title{{font-size:clamp(28px,4vw,40px);font-weight:800;text-align:center;margin-bottom:16px;color:var(--text)}}
.section-title::after{{content:'';display:block;width:60px;height:3px;background:var(--gradient);margin:16px auto 0;border-radius:2px}}
.section-text{{font-size:16px;color:var(--muted);max-width:700px;margin:0 auto 48px;text-align:center;line-height:1.8}}

/* Cards (formerly glass — now solid cards with shadow) */
.glass{{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:32px;text-align:center;transition:.3s cubic-bezier(.4,0,.2,1);box-shadow:var(--card-shadow)}}
.glass:hover{{transform:translateY(-4px);box-shadow:0 16px 48px rgba(0,0,0,0.1);border-color:var(--accent)}}

/* About */
.about-grid{{display:grid;grid-template-columns:1fr 1fr;gap:48px;align-items:center}}
.about-image{{border-radius:16px;overflow:hidden;aspect-ratio:6/5;box-shadow:var(--card-shadow)}}
.about-image img{{width:100%;height:100%;object-fit:cover;transition:.5s}}
.about-image:hover img{{transform:scale(1.03)}}
.about-subtitle{{font-size:24px;font-weight:700;margin-bottom:16px;color:var(--text)}}
.about-content p{{color:var(--muted);margin-bottom:16px;line-height:1.8}}
.about-stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:32px}}
.stat-item{{text-align:center}}
.stat-number{{font-size:36px;font-weight:800;background:var(--gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
.stat-suffix{{font-size:24px;font-weight:700;background:var(--gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
.stat-label{{display:block;font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:1px;margin-top:4px}}

/* Grids */
.services-grid,.pricing-grid,.testimonials-grid,.products-grid,.blog-grid,.features-grid,.team-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}}
.portfolio-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}

/* Services */
.service-card{{text-align:left;padding:32px}}
.service-icon{{font-size:36px;margin-bottom:16px}}
.service-card h3{{font-size:18px;font-weight:700;margin-bottom:8px}}
.service-card p{{font-size:14px;color:var(--muted);line-height:1.6;margin-bottom:16px}}
.service-link{{color:var(--accent);text-decoration:none;font-weight:600;font-size:14px;transition:.3s}}
.service-link:hover{{color:var(--secondary)}}

/* Portfolio */
.portfolio-item{{position:relative;border-radius:12px;overflow:hidden;aspect-ratio:4/3;cursor:pointer}}
.portfolio-item img{{width:100%;height:100%;object-fit:cover;transition:.5s}}
.portfolio-item:hover img{{transform:scale(1.1)}}
.portfolio-overlay{{position:absolute;inset:0;background:rgba(0,0,0,0.5);display:flex;align-items:center;justify-content:center;opacity:0;transition:.3s}}
.portfolio-title{{font-weight:600;font-size:14px;color:#fff}}
.portfolio-item:hover .portfolio-overlay{{opacity:1}}

/* Testimonials */
.testimonial-card{{text-align:left;padding:32px}}
.testimonial-stars{{color:#fbbf24;font-size:18px;margin-bottom:12px;letter-spacing:2px}}
.testimonial-quote{{font-size:15px;color:var(--muted);line-height:1.7;font-style:italic;margin-bottom:20px}}
.testimonial-author{{display:flex;align-items:center;gap:12px}}
.testimonial-avatar{{width:48px;height:48px;border-radius:50%;object-fit:cover;border:2px solid var(--border)}}
.testimonial-name{{display:block;font-weight:700;font-size:14px}}
.testimonial-role{{display:block;font-size:12px;color:var(--muted)}}

/* Contact */
.contact-grid{{display:grid;grid-template-columns:1fr 1fr;gap:48px;align-items:start}}
.contact-info{{display:flex;flex-direction:column;gap:24px}}
.contact-info-item{{display:flex;gap:16px;align-items:flex-start}}
.contact-icon{{font-size:24px}}
.contact-info-item h4{{font-weight:700;margin-bottom:4px}}
.contact-info-item p{{color:var(--muted);font-size:14px;line-height:1.6}}
.contact-form{{display:flex;flex-direction:column;gap:16px}}
.form-row{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.contact-form input,.contact-form textarea{{padding:14px 18px;border:1px solid var(--border);border-radius:12px;background:var(--card);color:var(--text);font-size:15px;outline:none;transition:.3s;font-family:inherit}}
.contact-form input:focus,.contact-form textarea:focus{{border-color:var(--accent);box-shadow:0 0 0 3px rgba({accent_rgb},0.12)}}

/* Newsletter */
.newsletter-wrapper{{background:var(--hero-bg);border:1px solid var(--border);border-radius:24px;padding:60px 40px;text-align:center;box-shadow:var(--card-shadow)}}
.newsletter-wrapper .section-title{{color:var(--text)}}
.newsletter-wrapper .section-title::after{{background:var(--gradient)}}
.newsletter-text{{color:var(--muted);max-width:500px;margin:0 auto 24px;font-size:15px}}
.newsletter-form{{max-width:500px;margin:0 auto;display:flex;gap:12px}}
.newsletter-form input{{flex:1;padding:14px 18px;border:1px solid var(--border);border-radius:12px;background:var(--card);color:var(--text);font-size:15px;outline:none;transition:.3s;font-family:inherit}}
.newsletter-form input::placeholder{{color:var(--muted)}}
.newsletter-form input:focus{{border-color:var(--accent);box-shadow:0 0 0 3px rgba({accent_rgb},0.12)}}
.newsletter-form .btn{{flex-shrink:0}}
.newsletter-form .btn:hover{{transform:translateY(-2px);box-shadow:0 8px 24px rgba({accent_rgb},0.2)}}

/* Products */
.product-card{{position:relative;overflow:hidden;padding:0}}
.product-badge{{position:absolute;top:12px;right:12px;background:var(--secondary);color:#fff;font-size:11px;font-weight:700;padding:4px 10px;border-radius:20px;z-index:1}}
.product-card img{{width:100%;aspect-ratio:1;object-fit:cover;border-radius:16px 16px 0 0}}
.product-card h3{{padding:16px 24px 0;font-size:16px;font-weight:700}}
.product-price{{font-size:20px;font-weight:800;background:var(--gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;padding:8px 24px}}
.product-card .btn-sm{{margin:0 24px 20px;width:calc(100% - 48px)}}

/* Pricing */
.pricing-card{{position:relative;padding:40px 32px;text-align:left}}
.pricing-card.featured{{border:2px solid var(--accent);transform:scale(1.05);box-shadow:0 8px 40px rgba({accent_rgb},0.1)}}
.pricing-badge{{position:absolute;top:-12px;left:50%;transform:translateX(-50%);background:var(--gradient);color:#fff;font-size:11px;font-weight:700;padding:4px 16px;border-radius:20px;white-space:nowrap}}
.pricing-tier{{font-size:14px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:1px}}
.pricing-price{{margin:16px 0 24px}}
.price-amount{{font-size:48px;font-weight:800}}
.price-period{{font-size:14px;color:var(--muted)}}
.pricing-features{{list-style:none;margin-bottom:24px}}
.pricing-features li{{padding:8px 0;font-size:14px;color:var(--muted);border-bottom:1px solid var(--border)}}
.pricing-card .btn{{width:100%;justify-content:center}}

/* Team */
.team-card{{padding:32px 24px;text-align:center}}
.team-photo{{width:120px;height:120px;border-radius:50%;object-fit:cover;margin-bottom:16px;border:3px solid rgba({accent_rgb},0.2)}}
.team-card h3{{font-size:18px;font-weight:700;margin-bottom:4px}}
.team-role{{font-size:13px;color:var(--accent);font-weight:600;text-transform:uppercase;letter-spacing:1px}}
.team-social{{display:flex;gap:12px;justify-content:center;margin-top:16px}}
.team-social a{{width:36px;height:36px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:rgba({accent_rgb},0.08);color:var(--accent);text-decoration:none;font-size:14px;transition:.3s}}
.team-social a:hover{{background:var(--accent);color:#fff}}

/* FAQ */
.faq-list{{max-width:700px;margin:0 auto}}
.faq-item{{margin-bottom:12px;border-radius:12px;overflow:hidden;border:1px solid var(--border);background:var(--card);box-shadow:var(--card-shadow)}}
.faq-question{{width:100%;padding:18px 24px;background:none;border:none;color:var(--text);font-size:16px;font-weight:600;text-align:left;cursor:pointer;display:flex;justify-content:space-between;align-items:center;font-family:inherit;transition:.3s}}
.faq-question:hover{{color:var(--accent)}}
.faq-toggle{{font-size:20px;transition:.3s;color:var(--accent)}}
.faq-item.active .faq-toggle{{transform:rotate(45deg)}}
.faq-answer{{max-height:0;overflow:hidden;transition:max-height .3s ease,padding .3s ease;padding:0 24px}}
.faq-item.active .faq-answer{{max-height:200px;padding:0 24px 18px}}
.faq-answer p{{color:var(--muted);font-size:14px;line-height:1.7}}

/* Blog */
.blog-card{{overflow:hidden;padding:0;text-align:left}}
.blog-image{{position:relative;aspect-ratio:16/9;overflow:hidden}}
.blog-image img{{width:100%;height:100%;object-fit:cover;transition:.5s}}
.blog-card:hover .blog-image img{{transform:scale(1.05)}}
.blog-tag{{position:absolute;top:12px;left:12px;background:var(--accent);color:#fff;font-size:11px;font-weight:600;padding:4px 12px;border-radius:20px}}
.blog-content{{padding:20px 24px 24px}}
.blog-content h3{{font-size:18px;font-weight:700;margin-bottom:8px;line-height:1.3}}
.blog-excerpt{{font-size:14px;color:var(--muted);line-height:1.6;margin-bottom:16px}}
.blog-link{{color:var(--accent);text-decoration:none;font-weight:600;font-size:14px;transition:.3s}}
.blog-link:hover{{color:var(--secondary)}}

/* Stats */
.stats-bar{{display:grid;grid-template-columns:repeat(4,1fr);gap:32px;text-align:center;padding:40px 0}}
.stat-block{{position:relative}}
.stat-block::after{{content:'';position:absolute;right:0;top:50%;transform:translateY(-50%);height:40px;width:1px;background:var(--border)}}
.stat-block:last-child::after{{display:none}}
.stat-number-lg{{font-size:48px;font-weight:800;background:var(--gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
.stat-suffix-lg{{font-size:28px;font-weight:700;background:var(--gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
.stat-text{{display:block;font-size:14px;color:var(--muted);margin-top:8px;text-transform:uppercase;letter-spacing:1px}}

/* Features */
.feature-item{{text-align:center;padding:32px 24px}}
.feature-icon{{font-size:40px;margin-bottom:16px;display:block}}
.feature-item h3{{font-size:16px;font-weight:700;margin-bottom:8px}}
.feature-item p{{font-size:14px;color:var(--muted);line-height:1.6}}

/* Auth Forms */
.auth-card{{max-width:420px;margin:0 auto;padding:48px 40px;text-align:center}}
.auth-card h2{{font-size:28px;font-weight:800;margin-bottom:8px;color:var(--text)}}
.auth-subtitle{{color:var(--muted);margin-bottom:32px;font-size:14px}}
.auth-form{{display:flex;flex-direction:column;gap:16px;text-align:left}}
.auth-form input{{padding:14px 18px;border:1px solid var(--border);border-radius:12px;background:var(--card);color:var(--text);font-size:15px;outline:none;transition:.3s;font-family:inherit}}
.auth-form input:focus{{border-color:var(--accent);box-shadow:0 0 0 3px rgba({accent_rgb},0.12)}}
.auth-options{{display:flex;justify-content:space-between;align-items:center;font-size:13px}}
.checkbox-label{{display:flex;align-items:center;gap:8px;color:var(--muted);cursor:pointer}}
.checkbox-label input{{accent-color:var(--accent)}}
.auth-link{{color:var(--accent);text-decoration:none;font-weight:600;transition:.3s}}
.auth-link:hover{{color:var(--secondary)}}
.auth-btn{{width:100%;justify-content:center;margin-top:8px}}
.auth-footer{{margin-top:24px;font-size:14px;color:var(--muted)}}

/* Footer */
footer{{padding:60px 0 30px;border-top:1px solid var(--border);color:var(--muted);font-size:14px}}
.footer-grid{{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:40px;margin-bottom:40px}}
.footer-brand h3{{font-size:20px;font-weight:800;background:var(--gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;margin-bottom:12px}}
.footer-brand p{{line-height:1.7;font-size:14px}}
.footer-col h4{{font-size:14px;font-weight:700;color:var(--text);margin-bottom:16px;text-transform:uppercase;letter-spacing:1px}}
.footer-col a{{display:block;color:var(--muted);text-decoration:none;font-size:14px;padding:4px 0;transition:.3s}}
.footer-col a:hover{{color:var(--accent)}}
.footer-bottom{{text-align:center;padding-top:24px;border-top:1px solid var(--border);font-size:13px}}
.footer-social{{display:flex;gap:12px;margin-top:12px}}
.footer-social a{{width:36px;height:36px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:rgba({accent_rgb},0.08);color:var(--accent);text-decoration:none;font-size:14px;transition:.3s}}
.footer-social a:hover{{background:var(--accent);color:#fff}}

/* Animations */
.fade-in{{opacity:0;transform:translateY(30px);transition:opacity .6s ease,transform .6s ease}}
.fade-in.visible{{opacity:1;transform:translateY(0)}}

/* Responsive 1024px */
@media(max-width:1024px){{
.hero .container{{grid-template-columns:1fr;gap:32px;text-align:center}}
.hero-content{{order:1}}
.hero-image{{order:2}}
.hero p{{margin:0 auto 32px}}
.hero-image img{{max-height:350px}}
.about-grid{{grid-template-columns:1fr;gap:32px}}
.about-stats{{grid-template-columns:repeat(2,1fr)}}
.contact-grid{{grid-template-columns:1fr}}
.footer-grid{{grid-template-columns:1fr 1fr}}
.services-grid,.pricing-grid,.testimonials-grid,.features-grid,.team-grid{{grid-template-columns:repeat(2,1fr)}}
.pricing-card.featured{{transform:scale(1)}}
}}

/* Responsive 768px */
@media(max-width:768px){{
.hero{{min-height:auto;padding:100px 24px 60px}}
.hero .container{{grid-template-columns:1fr}}
.hero-image img{{max-height:280px}}
.hero h1{{font-size:clamp(28px,10vw,40px)}}
.nav-links{{display:none;flex-direction:column;position:absolute;top:100%;left:0;right:0;background:var(--bg);padding:16px;border-bottom:1px solid var(--border);box-shadow:0 8px 24px rgba(0,0,0,0.08)}}
.nav-links.open{{display:flex}}
.hamburger{{display:flex}}
.services-grid,.pricing-grid,.testimonials-grid,.portfolio-grid,.products-grid,.blog-grid,.features-grid,.team-grid{{grid-template-columns:1fr}}
.about-stats{{grid-template-columns:repeat(2,1fr)}}
.stats-bar{{grid-template-columns:repeat(2,1fr);gap:24px}}
.stat-block::after{{display:none}}
.footer-grid{{grid-template-columns:1fr}}
.form-row{{grid-template-columns:1fr}}
.newsletter-form{{flex-direction:column}}
.footer-social{{justify-content:center}}
}}
'''

    nav_html = f'<nav id="navbar"><div class="container nav-inner"><a href="#home" class="logo">{biz}</a><button class="hamburger" id="hamburgerBtn" aria-label="Toggle navigation"><span></span><span></span><span></span></button><div class="nav-links" id="nav-links">{nav_links}</div></div></nav>'
    hero_img = imgs.get('hero', 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=800&h=600&fit=crop')
    hero_html = f'<section id="home" class="hero"><div class="container"><div class="hero-content"><p class="tagline">{tagline}</p><h1>{biz}</h1><p>{hero}</p><div style="display:flex;gap:12px;justify-content:flex-start;flex-wrap:wrap"><a href="#contact" class="btn">Get Started →</a><a href="#{"services" if "services" in sections else "about"}" class="btn btn-outline">Learn More</a></div></div><div class="hero-image"><img src="{hero_img}" alt="{biz}" loading="eager"></div></div></section>'

    footer_html = f'''<footer>
<div class="container">
<div class="footer-grid">
<div class="footer-brand">
<h3>{biz}</h3>
<p>We craft exceptional digital experiences that drive results. Let us help you build something extraordinary.</p>
<div class="footer-social"><a href="#">𝕏</a><a href="#">in</a><a href="#">f</a><a href="#">📷</a></div>
</div>
<div class="footer-col">
<h4>Company</h4>
<a href="#about">About</a>
<a href="#services">Services</a>
<a href="#portfolio">Portfolio</a>
<a href="#blog">Blog</a>
</div>
<div class="footer-col">
<h4>Support</h4>
<a href="#contact">Contact</a>
<a href="#faq">FAQ</a>
<a href="#">Help Center</a>
<a href="#">Status</a>
</div>
<div class="footer-col">
<h4>Legal</h4>
<a href="#">Privacy Policy</a>
<a href="#">Terms of Service</a>
<a href="#">Cookies</a>
<a href="#">License</a>
</div>
</div>
<div class="footer-bottom"><p>&copy; 2026 {biz}. All rights reserved.</p></div>
</div>
</footer>'''

    body = f'''{nav_html}
<main>
{hero_html}
{sections_html}
</main>
{footer_html}'''

    js = '''function initNavbar() {
  var navbar = document.getElementById('navbar');
  var ticking = false;
  window.addEventListener('scroll', function() {
    if (!ticking) {
      window.requestAnimationFrame(function() {
        navbar.classList.toggle('scrolled', window.scrollY > 50);
        ticking = false;
      });
      ticking = true;
    }
  });
}

function initHamburger() {
  var btn = document.getElementById('hamburgerBtn');
  var navLinks = document.getElementById('nav-links');
  if (!btn || !navLinks) return;
  btn.addEventListener('click', function() {
    this.classList.toggle('active');
    navLinks.classList.toggle('open');
  });
}

function closeNav() {
  var btn = document.getElementById('hamburgerBtn');
  var navLinks = document.getElementById('nav-links');
  if (btn) btn.classList.remove('active');
  if (navLinks) navLinks.classList.remove('open');
}

function initAnimations() {
  var observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
      }
    });
  }, { threshold: 0.1 });
  document.querySelectorAll('.fade-in').forEach(function(el) {
    observer.observe(el);
  });
}

function initContactForm() {
  var form = document.getElementById('contactForm');
  if (!form) return;
  form.addEventListener('submit', function(e) {
    e.preventDefault();
    var name = document.getElementById('formName').value.trim();
    var email = document.getElementById('formEmail').value.trim();
    var message = document.getElementById('formMessage').value.trim();
    if (!name || !email || !message) {
      alert('Please fill in all fields.');
      return;
    }
    if (!email.includes('@') || !email.includes('.')) {
      alert('Please enter a valid email address.');
      return;
    }
    alert('Thank you, ' + name + '! We will get back to you soon.');
    form.reset();
  });
}

function handleNewsletter(e) {
  var input = e.target.querySelector('input[type="email"]');
  if (input && input.value.trim()) {
    alert('Subscribed! Thank you.');
    input.value = '';
  }
}

function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach(function(anchor) {
    anchor.addEventListener('click', function(e) {
      var target = document.querySelector(this.getAttribute('href'));
      if (target) {
        e.preventDefault();
        closeNav();
        target.scrollIntoView({ behavior: 'smooth' });
      }
    });
  });
}

function initCountUp() {
  var counters = document.querySelectorAll('[data-target]');
  var observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(entry) {
      if (entry.isIntersecting && !entry.target.dataset.counted) {
        entry.target.dataset.counted = 'true';
        var target = parseInt(entry.target.getAttribute('data-target'));
        var duration = 2000;
        var start = 0;
        var startTime = null;
        function animate(currentTime) {
          if (!startTime) startTime = currentTime;
          var progress = Math.min((currentTime - startTime) / duration, 1);
          var eased = 1 - Math.pow(1 - progress, 3);
          entry.target.textContent = Math.floor(eased * target);
          if (progress < 1) {
            requestAnimationFrame(animate);
          } else {
            entry.target.textContent = target;
          }
        }
        requestAnimationFrame(animate);
      }
    });
  }, { threshold: 0.3 });
  counters.forEach(function(counter) { observer.observe(counter); });
}

function initFaq() {
  document.querySelectorAll('.faq-question').forEach(function(btn) {
    btn.addEventListener('click', function() {
      var item = this.parentElement;
      var wasActive = item.classList.contains('active');
      document.querySelectorAll('.faq-item.active').forEach(function(el) { el.classList.remove('active'); });
      if (!wasActive) item.classList.add('active');
    });
  });
}

function initAuthForms() {
  var loginForm = document.getElementById('loginForm');
  if (loginForm) {
    loginForm.addEventListener('submit', function(e) {
      e.preventDefault();
      alert('Signed in successfully!');
    });
  }
  var registerForm = document.getElementById('registerForm');
  if (registerForm) {
    registerForm.addEventListener('submit', function(e) {
      e.preventDefault();
      var pw = registerForm.querySelectorAll('input[type="password"]');
      if (pw.length >= 2 && pw[0].value !== pw[1].value) {
        alert('Passwords do not match.');
        return;
      }
      alert('Account created successfully!');
    });
  }
}

document.addEventListener('DOMContentLoaded', function() {
  initNavbar();
  initHamburger();
  initAnimations();
  initContactForm();
  initSmoothScroll();
  initCountUp();
  initFaq();
  initAuthForms();
});
'''

    css = custom_css or default_css
    if 'scroll-behavior' not in css:
        css = 'html{scroll-behavior:smooth}\n' + css

    return body, css, js


def template_html(plan: dict, custom_css: str = None) -> str:
    """Return a single self-contained HTML string (for iframe preview)."""
    body, css, js = _build_html_parts(plan, custom_css)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{plan.get("business_name", "Website")} | {plan.get("website_type", "general").title()} Website</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<style>
{css}
</style>
</head>
<body>
{body}
<script>
{js}
</script>
</body>
</html>'''


def export_files(plan: dict, custom_css: str = None) -> dict:
    """Return dict of filename->content for a multi-page website export."""
    biz = plan.get('business_name', 'Website')
    tagline = plan.get('tagline', 'Welcome')
    wtype = plan.get('website_type', 'general')
    services = plan.get('services', ['Service'])
    hero = plan.get('hero_description', 'Welcome to our website.')
    style_name = plan.get('style', 'modern')
    sections = plan.get('sections', ['home', 'about', 'contact'])
    imgs = _get_images(wtype, plan)
    body, css, js = _build_html_parts(plan, custom_css)

    pages = {
        'home': 'index.html',
        'about': 'about.html',
        'services': 'services.html',
        'portfolio': 'portfolio.html',
        'testimonials': 'testimonials.html',
        'products': 'products.html',
        'pricing': 'pricing.html',
        'team': 'team.html',
        'faq': 'faq.html',
        'blog': 'blog.html',
        'contact': 'contact.html',
        'login': 'login.html',
        'register': 'register.html',
    }

    nav_links_html = ''.join(
        f'<a href="{pages.get(s, s+".html")}"{" class=\"active\"" if False else ""}>{s.replace("_"," ").title()}</a>'
        for s in sections if s != 'home'
    )
    mobile_nav = ''.join(
        f'<a href="{pages.get(s, s+".html")}" onclick="closeNav()">{s.replace("_"," ").title()}</a>'
        for s in sections if s != 'home'
    )

    def make_page(filename, active_section, section_content_html, extra_head=''):
        is_home = active_section == 'home'
        return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{biz} | {active_section.replace("_"," ").title()}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
{extra_head}
</head>
<body>
<nav id="navbar"><div class="container nav-inner">
<a href="index.html" class="logo">{biz}</a>
<button class="hamburger" id="hamburgerBtn" aria-label="Toggle navigation"><span></span><span></span><span></span></button>
<div class="nav-links" id="nav-links">{nav_links_html}</div>
</div></nav>
<main>
{section_content_html}
</main>
<footer><div class="container">
<div class="footer-content">
<div class="footer-brand">
<a href="index.html" class="logo">{biz}</a>
<p>{tagline}. Crafting exceptional digital experiences that drive results and inspire growth.</p>
</div>
<div class="footer-col"><h4>Services</h4>{"".join(f'<a href="services.html">{s}</a>' for s in services[:4])}</div>
<div class="footer-col"><h4>Company</h4><a href="about.html">About</a><a href="portfolio.html">Portfolio</a><a href="blog.html">Blog</a><a href="contact.html">Contact</a></div>
<div class="footer-col"><h4>Connect</h4><a href="#">Twitter</a><a href="#">LinkedIn</a><a href="#">Instagram</a><a href="#">GitHub</a></div>
</div>
<div class="footer-bottom">
<p>&copy; 2026 {biz}. All rights reserved.</p>
<div class="social-links"><a href="#">Privacy</a><a href="#">Terms</a><a href="#">Cookies</a></div>
</div>
</div></footer>
<script src="app.js"></script>
</body>
</html>'''

    files = {'style.css': css, 'app.js': js}

    section_html_blocks = {
        'home': f'''<section id="home" class="hero">
<div class="container">
<div class="hero-content">
<p class="tagline">{tagline}</p>
<h1>{biz}</h1>
<p>{hero}</p>
<div class="hero-buttons">
<a href="contact.html" class="btn">Get Started →</a>
<a href="{"services.html" if "services" in sections else "about.html"}" class="btn btn-outline">Learn More</a>
</div>
</div>
<div class="hero-image">
<img src="{imgs.get('hero', 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=800&h=600&fit=crop')}" alt="{biz}" loading="eager">
</div>
</div>
</section>''',
        'about': f'''<section id="about" class="section fade-in"><div class="container">
<h2 class="section-title">About {biz}</h2>
<div class="about-grid">
<div class="about-image"><img src="{imgs.get('about', 'https://images.unsplash.com/photo-1497366216548-37526070297c?w=600&h=500&fit=crop')}" alt="About {biz}" loading="lazy"></div>
<div class="about-content">
<h3>We Craft Digital Experiences That Matter</h3>
<p>{hero} With over a decade of hands-on experience, we've helped startups, enterprises, and everything in between transform bold ideas into measurable outcomes — from concept through launch and beyond.</p>
<p>Our multidisciplinary team blends user-centered design thinking with battle-tested engineering practices. We obsess over performance, accessibility, and visual polish so the final product doesn't just meet requirements — it delights the people who use it every day.</p>
<p>From initial discovery workshops to post-launch analytics, we treat every engagement as a partnership. Transparent communication, iterative milestones, and data-driven decisions keep projects on track and outcomes aligned with your business goals.</p>
<div class="about-stats">
<div class="stat"><span class="stat-number" data-target="150">0</span><span class="stat-label">Projects Completed</span></div>
<div class="stat"><span class="stat-number" data-target="98">0</span><span class="stat-label">Client Satisfaction</span></div>
<div class="stat"><span class="stat-number" data-target="12">0</span><span class="stat-label">Years Experience</span></div>
<div class="stat"><span class="stat-number" data-target="50">0</span><span class="stat-label">Team Members</span></div>
</div>
<a href="contact.html" class="btn">Work With Us</a>
</div>
</div></div></section>''',
        'services': f'''<section id="services" class="section fade-in"><div class="container">
<h2 class="section-title">Our Services</h2>
<p class="section-text">We offer a comprehensive range of services designed to elevate your brand and accelerate your growth — each one backed by proven methodology and a relentless commitment to quality.</p>
<div class="services-grid">{"".join(f'''<div class="service-card glass">
<div class="service-icon">{"✦◆⬡◇△⬢◈⬥▼●"[i % 10]}</div>
<h3>{s}</h3>
<p>Our {s.lower()} practice combines deep domain expertise with cutting-edge tools and processes. From initial discovery and strategy through execution and optimization, we tailor every engagement to your specific goals, timeline, and budget. You get a dedicated team invested in your success — not a one-size-fits-all template.</p>
<a href="contact.html" class="service-link">Discuss Your Project →</a>
</div>''' for i, s in enumerate(services))}</div>
</div></section>''',
        'portfolio': f'''<section id="portfolio" class="section fade-in"><div class="container">
<h2 class="section-title">Featured Work</h2>
<p class="section-text">A selection of our recent projects that showcase our expertise and creativity.</p>
<div class="portfolio-grid">
<div class="portfolio-item"><div class="portfolio-overlay"><span>Brand Identity</span></div><img src="{imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop'])[0]}" alt="Project 1" loading="lazy"></div>
<div class="portfolio-item"><div class="portfolio-overlay"><span>Web Design</span></div><img src="{imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop'])[1]}" alt="Project 2" loading="lazy"></div>
<div class="portfolio-item"><div class="portfolio-overlay"><span>Mobile App</span></div><img src="{imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop'])[2]}" alt="Project 3" loading="lazy"></div>
<div class="portfolio-item"><div class="portfolio-overlay"><span>E-Commerce</span></div><img src="{imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=600&h=400&fit=crop'])[3]}" alt="Project 4" loading="lazy"></div>
<div class="portfolio-item"><div class="portfolio-overlay"><span>Marketing</span></div><img src="{imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1454165804606-c3d57bc86b40?w=600&h=400&fit=crop'])[4]}" alt="Project 5" loading="lazy"></div>
<div class="portfolio-item"><div class="portfolio-overlay"><span>Strategy</span></div><img src="{imgs.get('portfolio', ['https://images.unsplash.com/photo-1460925895917-afdab827c52f?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1553877522-43269d4ea984?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1504868584819-f8e8b4b6d7e3?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1551288049-bebda4e38f71?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1454165804606-c3d57bc86b40?w=600&h=400&fit=crop','https://images.unsplash.com/photo-1542744173-8e7e53415bb0?w=600&h=400&fit=crop'])[5]}" alt="Project 6" loading="lazy"></div>
</div></div></section>''',
        'testimonials': f'''<section id="testimonials" class="section fade-in"><div class="container">
<h2 class="section-title">What Our Clients Say</h2>
<div class="testimonials-grid">
<div class="testimonial-card glass"><div class="testimonial-stars">★★★★★</div><p class="testimonial-quote">"Within three months of launching the new site, our organic traffic increased by 62% and our bounce rate dropped by nearly half. The team didn't just build pages — they rebuilt our entire digital presence with SEO, speed, and conversion optimization baked in from day one."</p><div class="testimonial-author"><img src="https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=80&h=80&fit=crop" alt="Emily Watson" class="testimonial-avatar"><div><strong>Emily Watson</strong><span>VP of Marketing, TechStart Inc.</span></div></div></div>
<div class="testimonial-card glass"><div class="testimonial-stars">★★★★★</div><p class="testimonial-quote">"We needed a partner who could move fast without cutting corners, and that's exactly what we got. They delivered a complex multi-tenant platform two weeks ahead of schedule, and their post-launch support has been phenomenal. Our NPS score jumped from 34 to 71 after relaunch."</p><div class="testimonial-author"><img src="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=80&h=80&fit=crop" alt="Michael Chen" class="testimonial-avatar"><div><strong>Michael Chen</strong><span>CTO, GrowthLab</span></div></div></div>
<div class="testimonial-card glass"><div class="testimonial-stars">★★★★★</div><p class="testimonial-quote">"I've worked with a dozen agencies over the past decade and none came close to this level of strategic thinking paired with flawless execution. They challenged our assumptions, proposed better solutions, and delivered a product that genuinely moves the needle for our business."</p><div class="testimonial-author"><img src="https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=80&h=80&fit=crop" alt="Sarah Davis" class="testimonial-avatar"><div><strong>Sarah Davis</strong><span>Director of Product, Nexus Corp</span></div></div></div>
</div></div></section>''',
        'products': f'''<section id="products" class="section fade-in"><div class="container">
<h2 class="section-title">Our Products</h2>
<p class="section-text">Discover our curated selection of premium products, handcrafted with meticulous attention to materials, performance, and user experience.</p>
<div class="products-grid">
<div class="product-card glass"><div class="product-image"><img src="{imgs.get('products', ['https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop'])[0]}" alt="Product 1" loading="lazy"><div class="product-badge">New</div></div><h3>Signature Collection</h3><p class="product-desc">Handcrafted from premium materials, each piece undergoes rigorous quality testing to ensure lasting beauty and durability. Designed for everyday use with a focus on ergonomic comfort and timeless aesthetics.</p><div class="product-footer"><span class="price">$99</span><button class="btn btn-sm">Add to Cart</button></div></div>
<div class="product-card glass"><div class="product-image"><img src="{imgs.get('products', ['https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop','https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop'])[1]}" alt="Product 2" loading="lazy"><div class="product-badge">Best Seller</div></div><h3>Pro Performance Line</h3><p class="product-desc">Engineered for power users who demand the best. Featuring advanced materials, precision-machined components, and a finish that resists scratches and daily wear. Backed by our 3-year satisfaction guarantee.</p><div class="product-footer"><span class="price">$149</span><button class="btn btn-sm">Add to Cart</button></div></div>
<div class="product-card glass"><div class="product-image"><img src="{imgs.get('products', ['https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=400&fit=crop','https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=400&fit=crop','https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=400&fit=crop'])[2]}" alt="Product 3" loading="lazy"></div><h3>Essentials Starter Kit</h3><p class="product-desc">The perfect entry point for those who appreciate quality without compromise. Includes everything you need to get started, with seamless upgrade paths as your needs grow. Free shipping on all orders over $50.</p><div class="product-footer"><span class="price">$79</span><button class="btn btn-sm">Add to Cart</button></div></div>
</div></div></section>''',
        'pricing': f'''<section id="pricing" class="section fade-in"><div class="container">
<h2 class="section-title">Pricing Plans</h2>
<p class="section-text">Choose the plan that fits your needs. Every tier includes a 14-day free trial, no credit card required. Upgrade or downgrade anytime as your business evolves.</p>
<div class="pricing-grid">
<div class="pricing-card glass"><div class="pricing-header"><h3>Starter</h3><div class="price"><span class="price-amount">$29</span><span class="price-period">/month</span></div></div><ul class="pricing-features"><li>5 Active Projects</li><li>10 GB Cloud Storage</li><li>Basic Analytics Dashboard</li><li>Email Support (48-hr response)</li><li>SSL Certificate Included</li><li>Mobile-Responsive Design</li></ul><button class="btn btn-outline">Start Free Trial</button></div>
<div class="pricing-card glass featured"><div class="pricing-badge">Most Popular</div><div class="pricing-header"><h3>Professional</h3><div class="price"><span class="price-amount">$79</span><span class="price-period">/month</span></div></div><ul class="pricing-features"><li>Unlimited Projects</li><li>100 GB Cloud Storage</li><li>Advanced Analytics & Reporting</li><li>Priority Support (4-hr response)</li><li>Custom Domain & SSL</li><li>Team Collaboration (up to 10 seats)</li><li>API Access & Webhooks</li><li>Custom Integrations</li></ul><button class="btn">Start Free Trial</button></div>
<div class="pricing-card glass"><div class="pricing-header"><h3>Enterprise</h3><div class="price"><span class="price-amount">$199</span><span class="price-period">/month</span></div></div><ul class="pricing-features"><li>Everything in Professional</li><li>Unlimited Storage & Bandwidth</li><li>Dedicated Account Manager</li><li>24/7 Phone & Chat Support</li><li>Custom SLA with 99.9% Uptime</li><li>SSO & Advanced Security</li><li>On-Premise Deployment Option</li><li>White-Label Branding</li></ul><button class="btn btn-outline">Contact Sales</button></div>
</div></div></section>''',
        'team': f'''<section id="team" class="section fade-in"><div class="container">
<h2 class="section-title">Meet Our Team</h2>
<p class="section-text">The talented people behind our success — passionate specialists who bring diverse expertise to every project and share a relentless drive for excellence.</p>
<div class="team-grid">
<div class="team-card glass"><div class="team-photo"><img src="{imgs.get('team', ['https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop'])[0]}" alt="Alex Morgan" loading="lazy"></div><h3>Alex Morgan</h3><span class="team-role">Founder & CEO</span><p>Former product lead at two Y Combinator startups. Alex brings 15 years of experience building high-performance teams and scaling digital products from zero to millions of users.</p><div class="team-social"><a href="#">LinkedIn</a><a href="#">Twitter</a></div></div>
<div class="team-card glass"><div class="team-photo"><img src="{imgs.get('team', ['https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop'])[1]}" alt="Jordan Lee" loading="lazy"></div><h3>Jordan Lee</h3><span class="team-role">Creative Director</span><p>Award-winning designer with a background in architecture and fine art. Jordan's design philosophy centers on the belief that beauty and function are inseparable — and that every pixel matters.</p><div class="team-social"><a href="#">LinkedIn</a><a href="#">Twitter</a></div></div>
<div class="team-card glass"><div class="team-photo"><img src="{imgs.get('team', ['https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop'])[2]}" alt="Casey Kim" loading="lazy"></div><h3>Casey Kim</h3><span class="team-role">Lead Designer</span><p>With expertise spanning UI/UX, motion design, and design systems, Casey ensures every interaction feels intuitive and delightful. Previously led design at a Series B SaaS company.</p><div class="team-social"><a href="#">LinkedIn</a><a href="#">Twitter</a></div></div>
<div class="team-card glass"><div class="team-photo"><img src="{imgs.get('team', ['https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=300&h=300&fit=crop','https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=300&h=300&fit=crop'])[3]}" alt="Riley Chen" loading="lazy"></div><h3>Riley Chen</h3><span class="team-role">Head of Marketing</span><p>Data-driven marketer who has managed seven-figure ad budgets and built organic growth engines from scratch. Riley specializes in turning brand stories into measurable pipeline results.</p><div class="team-social"><a href="#">LinkedIn</a><a href="#">Twitter</a></div></div>
</div></div></section>''',
        'faq': f'''<section id="faq" class="section fade-in"><div class="container">
<h2 class="section-title">Frequently Asked Questions</h2>
<p class="section-text">Find answers to common questions. Can't find what you're looking for? Contact us directly — we respond within a few hours during business days.</p>
<div class="faq-list">
<div class="faq-item glass"><h3 class="faq-question" onclick="this.parentElement.classList.toggle('active')">How long does a typical project take?<span class="faq-toggle">+</span></h3><div class="faq-answer"><p>A standard website project takes 4–6 weeks from kickoff to launch. More complex builds — such as custom platforms, e-commerce stores with hundreds of SKUs, or integrations with third-party systems — typically run 8–12 weeks. We provide a detailed timeline with milestones during our initial discovery session, and we stick to it.</p></div></div>
<div class="faq-item glass"><h3 class="faq-question" onclick="this.parentElement.classList.toggle('active')">What is your pricing structure?<span class="faq-toggle">+</span></h3><div class="faq-answer"><p>We offer transparent, fixed-price packages starting at $2,500 for brochure sites and scaling up for custom applications. Every quote includes a full scope document so there are no surprises. Payment is split into milestone-based installments — typically 30% upfront, 40% at midpoint, and 30% on launch.</p></div></div>
<div class="faq-item glass"><h3 class="faq-question" onclick="this.parentElement.classList.toggle('active')">Do you provide ongoing support?<span class="faq-toggle">+</span></h3><div class="faq-answer"><p>Absolutely. After launch, we offer monthly maintenance plans that cover security patches, performance monitoring, content updates, and technical support. Our support team has a guaranteed 4-hour response time on weekdays, and our Pro and Enterprise clients get access to a dedicated Slack channel.</p></div></div>
<div class="faq-item glass"><h3 class="faq-question" onclick="this.parentElement.classList.toggle('active')">Can I see examples of your work?<span class="faq-toggle">+</span></h3><div class="faq-answer"><p>Yes — our portfolio section showcases selected projects across industries. For deeper insights, we're happy to share detailed case studies with real metrics (traffic growth, conversion improvements, revenue impact) relevant to your specific industry. Just ask during your consultation.</p></div></div>
<div class="faq-item glass"><h3 class="faq-question" onclick="this.parentElement.classList.toggle('active')">What technologies do you use?<span class="faq-toggle">+</span></h3><div class="faq-answer"><p>We choose the best tool for each project rather than forcing a single stack. Common choices include React and Next.js for frontends, Node.js or Python for backends, and PostgreSQL or MongoDB for data. We'll recommend the right approach based on your performance needs, scalability requirements, and team capabilities.</p></div></div>
</div></div></section>''',
        'blog': f'''<section id="blog" class="section fade-in"><div class="container">
<h2 class="section-title">Latest Insights</h2>
<p class="section-text">Thoughts, stories, and actionable ideas from our team — covering design, engineering, and the strategies behind the best digital products.</p>
<div class="blog-grid">
<div class="blog-card glass"><div class="blog-image"><img src="{imgs.get('blog', ['https://images.unsplash.com/photo-1499750310107-5fef28a66643?w=600&h=300&fit=crop'])[0]}" alt="Blog 1" loading="lazy"></div><div class="blog-content"><span class="blog-tag">Industry</span><h3>The Future of Digital Innovation in 2026</h3><p>We break down the five emerging trends — from AI-native interfaces to edge computing — that will separate market leaders from everyone else in the year ahead, with real-world examples and investment priorities.</p><a href="#" class="blog-link">Read More →</a></div></div>
<div class="blog-card glass"><div class="blog-image"><img src="{imgs.get('blog', ['https://images.unsplash.com/photo-1499750310107-5fef28a66643?w=600&h=300&fit=crop','https://images.unsplash.com/photo-1486312338219-ce68d2c6f44d?w=600&h=300&fit=crop'])[1]}" alt="Blog 2" loading="lazy"></div><div class="blog-content"><span class="blog-tag">Design</span><h3>Building User-Centric Digital Products</h3><p>A deep dive into the research methods, usability testing frameworks, and iteration cycles that turn good intentions into products users genuinely love — backed by data from over 200 projects we've delivered.</p><a href="#" class="blog-link">Read More →</a></div></div>
<div class="blog-card glass"><div class="blog-image"><img src="{imgs.get('blog', ['https://images.unsplash.com/photo-1499750310107-5fef28a66643?w=600&h=300&fit=crop','https://images.unsplash.com/photo-1486312338219-ce68d2c6f44d?w=600&h=300&fit=crop','https://images.unsplash.com/photo-1517694712202-14dd9538aa97?w=600&h=300&fit=crop'])[2]}" alt="Blog 3" loading="lazy"></div><div class="blog-content"><span class="blog-tag">Strategy</span><h3>Scaling Your Business with Smart Technology</h3><p>How to evaluate, adopt, and integrate the right technology stack at each growth stage — so you scale efficiently without accumulating technical debt that slows you down later.</p><a href="#" class="blog-link">Read More →</a></div></div>
</div></div></section>''',
        'contact': f'''<section id="contact" class="section fade-in"><div class="container">
<h2 class="section-title">Get In Touch</h2>
<p class="section-text">Ready to start your project or just have a question? We'd love to hear from you. Send us a message and we'll respond within one business day — usually much sooner.</p>
<div class="contact-grid">
<div class="contact-info">
<div class="contact-item"><div class="contact-icon">📍</div><div><strong>Visit Us</strong><p>123 Creative Avenue, Design District<br>New York, NY 10001 — Walk-ins welcome by appointment</p></div></div>
<div class="contact-item"><div class="contact-icon">📧</div><div><strong>Email Us</strong><p>hello@{biz.lower().replace(" ","")}.com<br>support@{biz.lower().replace(" ","")}.com</p></div></div>
<div class="contact-item"><div class="contact-icon">📞</div><div><strong>Call Us</strong><p>+1 (555) 123-4567<br>Mon - Fri, 9am - 6pm EST</p></div></div>
</div>
<form id="contactForm" class="contact-form">
<div class="form-row"><input type="text" id="formName" placeholder="Your Name" required><input type="email" id="formEmail" placeholder="Your Email" required></div>
<textarea id="formMessage" placeholder="Tell us about your project, timeline, and goals..." rows="5" required></textarea>
<button type="submit" class="btn">Send Message →</button>
</form>
</div></div></section>''',
        'login': f'''<section id="login" class="section fade-in"><div class="auth-container">
<div class="auth-card glass">
<h2>Welcome Back</h2>
<p>Sign in to your account to continue</p>
<form id="loginForm" class="auth-form" onsubmit="event.preventDefault();alert('Login successful!')">
<input type="email" placeholder="Email address" required>
<input type="password" placeholder="Password" required>
<div class="auth-options"><label><input type="checkbox"> Remember me</label><a href="#">Forgot password?</a></div>
<button type="submit" class="btn">Sign In</button>
</form>
<p class="auth-switch">Don't have an account? <a href="register.html">Sign up</a></p>
</div></div></section>''',
        'register': f'''<section id="register" class="section fade-in"><div class="auth-container">
<div class="auth-card glass">
<h2>Create Account</h2>
<p>Join us and start your journey</p>
<form id="registerForm" class="auth-form" onsubmit="event.preventDefault();alert('Account created!')">
<input type="text" placeholder="Full name" required>
<input type="email" placeholder="Email address" required>
<input type="password" placeholder="Create password" required>
<input type="password" placeholder="Confirm password" required>
<label class="auth-terms"><input type="checkbox" required> I agree to the <a href="#">Terms of Service</a></label>
<button type="submit" class="btn">Create Account</button>
</form>
<p class="auth-switch">Already have an account? <a href="login.html">Sign in</a></p>
</div></div></section>''',
    }

    for section in sections:
        filename = pages.get(section, section + '.html')
        content = section_html_blocks.get(section, '')
        if section == 'home':
            content += '\n'.join(section_html_blocks.get(s, '') for s in sections if s != 'home')
        files[filename] = make_page(filename, section, content)

    files['README.txt'] = f'Website: {biz}\nGenerated by AI Website Builder\nOpen index.html in a browser.\n'
    return files


def generate_full_html(plan: dict) -> str:
    biz = plan.get('business_name', 'My Business')
    tagline = plan.get('tagline', 'Welcome')
    services = plan.get('services', ['Service'])
    hero = plan.get('hero_description', 'Welcome.')
    wtype = plan.get('website_type', 'general')
    style_name = plan.get('style', 'modern')
    colors = STYLE_PRESETS.get(style_name, STYLE_PRESETS['modern'])
    sections = plan.get('sections', ['home', 'about', 'contact'])
    section_list = ', '.join(s for s in sections if s != 'home')
    services_list = ', '.join(services)

    prompt = f"""Generate a complete single-file HTML website with all CSS and JS inline.

BUSINESS: {biz} | TAGLINE: {tagline} | TYPE: {wtype}
SECTIONS: {section_list}
SERVICES: {services_list}
COLORS: bg={colors['bg']}, text={colors['text']}, accent={colors['accent']}, secondary={colors['secondary']}

REQUIREMENTS:
- All CSS in <style>, all JS in <script> tags, self-contained
- Google Fonts: Inter (400-800)
- CSS variables on :root, fixed navbar with backdrop-filter blur, hamburger menu on mobile
- Hero: full height, gradient overlay, large heading, two CTA buttons
- Use class="section fade-in" on all sections, IntersectionObserver for scroll animations
- Service cards with glassmorphism (rgba bg + backdrop-filter:blur), hover lift effect
- Contact form with styled inputs and focus glow
- Footer with 4-column grid and social links
- Use picsum.photos for all images: portfolio items, team photos, products
- Responsive: mobile nav slides down, grids collapse to 1 column at 768px
- Smooth scroll, custom scrollbar, gradient text headings

Include ONLY sections: {section_list}. Output ONLY HTML starting with <!DOCTYPE html>."""

    r = requests.post(OLLAMA_URL, json={
        'model': MODEL, 'prompt': prompt, 'stream': False,
        'options': {'num_predict': 2048, 'temperature': 0.25}
    }, timeout=300)
    text = r.json()['response']
    if '```html' in text: text = text.split('```html')[1].split('```')[0].strip()
    elif '```' in text: text = text.split('```')[1].split('```')[0].strip()
    if not text.startswith('<!DOCTYPE'): text = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n<title>Website</title>\n</head>\n<body>\n' + text + '\n</body>\n</html>'
    if '</html>' not in text: text += '\n</body>\n</html>'
    return text


def export_zip(html_or_plan, biz_or_css=None, custom_css=None) -> io.BytesIO:
    """Export as separate files. Accept either (html, biz) or (plan, biz, custom_css)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        if isinstance(html_or_plan, dict):
            files = export_files(html_or_plan, biz_or_css)
            biz = html_or_plan.get('business_name', 'Website')
        else:
            files = {'index.html': html_or_plan, 'style.css': '', 'app.js': ''}
            biz = biz_or_css or 'Website'
        for filename, content in files.items():
            zf.writestr(filename, content)
    buf.seek(0)
    return buf


def is_available() -> bool:
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        if r.status_code == 200:
            return any(m['name'] == MODEL for m in r.json().get('models', []))
    except:
        pass
    return False


def list_models() -> list:
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        if r.status_code == 200:
            return [m['name'] for m in r.json().get('models', [])]
    except:
        pass
    return []
