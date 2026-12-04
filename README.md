# Create virtual environment
$(brew --prefix)/bin/python3.12 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run application
python -m currency_converter