# AI Resume Parsing & Job Description Analysis

An intelligent application that analyzes job descriptions against candidate CVs using AI, providing detailed evaluations, gap analysis, and improvement suggestions.

## Features

- **Job Description Analysis**: Extract and structure key requirements from job postings
- **CV Evaluation**: Analyze candidate resumes against job requirements
- **Gap Analysis**: Identify skill and experience gaps between CV and job requirements
- **AI-Powered Suggestions**: Generate actionable improvement recommendations
- **CV Rewriting**: AI-assisted CV enhancement based on identified gaps
- **Dual Mode Operation**: Support for both hiring managers and job seekers

## Architecture Improvements

The codebase has been significantly improved with:

- **Type Safety**: Full type hints throughout the codebase
- **Error Handling**: Comprehensive error handling and validation
- **Configuration Management**: Centralized configuration with environment variable support
- **Code Organization**: Better separation of concerns and method organization
- **Security**: Removed hardcoded API keys, now uses environment variables
- **Documentation**: Comprehensive docstrings and inline documentation
- **Data Structures**: Proper data classes for structured results

## Setup

### Prerequisites

- Python 3.8+
- OpenAI API key

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd resume-ai-analyzer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
# Copy the template environment file
cp env.template .env

# Edit .env with your OpenAI API key
OPENAI_API_KEY=your_actual_api_key_here
```

4. Run the application:
```bash
streamlit run app.py
```

## Configuration

The application can be configured through environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | Your OpenAI API key | Required |
| `OPENAI_MODEL` | Model to use for analysis | `gpt-4o-mini` |
| `OPENAI_TEMPERATURE` | LLM response randomness | `0.7` |
| `MIN_CONTENT_LENGTH` | Minimum content length for analysis | `50` |
| `SUCCESS_SCORE_THRESHOLD` | Score threshold for success | `85` |
| `FAILURE_SCORE_THRESHOLD` | Score threshold for failure | `45` |

## Usage

### Hiring Mode
1. Upload a job description (PDF)
2. Upload a candidate's CV (PDF)
3. Get detailed evaluation and scoring
4. Review candidate fit and recommendations

### Candidate Mode
1. Upload a job description (PDF)
2. Upload your CV (PDF)
3. Receive gap analysis and improvement suggestions
4. Generate an enhanced CV based on feedback

## Code Structure

```
resume-ai-analyzer/
├── app.py              # Streamlit web application
├── scripts.py          # Core AI utilities and evaluation logic
├── prompts.py          # AI prompt templates
├── config.py           # Configuration management
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

### Key Classes

- **`AIUtilities`**: Main class for AI-powered analysis
- **`EvaluationResult`**: Data class for structured evaluation results
- **`AppConfig`**: Configuration management with environment variable support

## Security

- **No hardcoded API keys**: All sensitive data is loaded from environment variables
- **Input validation**: Comprehensive validation of all user inputs
- **Error handling**: Secure error messages that don't expose internal details

## Error Handling

The application includes robust error handling for:
- Missing or invalid API keys
- File processing errors
- AI model failures
- Invalid input data
- Network connectivity issues

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with proper type hints and error handling
4. Add tests if applicable
5. Submit a pull request

## License

MIT License

Copyright (c) 2024 AI Resume Parsing & Job Description Analysis