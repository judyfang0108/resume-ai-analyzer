import os
import json
import re
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableParallel
from prompts import Prompts
from config import config
from dotenv import load_dotenv


load_dotenv()

@dataclass
class EvaluationResult:
    """Data class for structured evaluation results"""
    candidate_name: str
    job_title: str
    overall_score: int
    experience_penalty: str
    critical_penalties: List[str]
    positives: List[str]
    gaps: List[str]
    recommendation: str
    jd_summary: str


class AIUtilities:
    """
    AI-powered utilities for job description and CV analysis.
    
    This class provides methods for evaluating job descriptions against CVs,
    generating improvement suggestions, and rewriting CVs based on feedback.
    """

    def __init__(self):
        """Initialize AI Utilities instance"""
        self.llm: Optional[ChatOpenAI] = None
        self._is_initialized = False

    def initialize_llm(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini", temperature: float = 0.7) -> None:
        """
        Initialize OpenAI LLM with configured model.
        
        Args:
            api_key: OpenAI API key. If None, will try to get from environment
            model: Model to use for LLM operations
            temperature: Temperature setting for LLM responses
            
        Raises:
            ValueError: If API key is not provided and not found in environment
            RuntimeError: If LLM initialization fails
        """
        try:
            # Get API key from parameter or environment variable
            if api_key is None:
                api_key = os.getenv('OPENAI_API_KEY')
                if not api_key:
                    raise ValueError("OpenAI API key not provided and OPENAI_API_KEY environment variable not set")
            
            self.llm = ChatOpenAI(
                openai_api_key=api_key,
                model=model,
                temperature=temperature,
            )
            self._is_initialized = True
            
        except Exception as e:
            raise RuntimeError(f"Failed to initialize LLM: {str(e)}")

    def _ensure_initialized(self) -> None:
        """Ensure LLM is initialized before use"""
        if not self._is_initialized or self.llm is None:
            raise RuntimeError("LLM not initialized. Call initialize_llm() first.")

    def _create_chain(self, system_prompt: str, human_prompt: str) -> Any:
        """
        Build LangChain prompt template for LLM evaluation.
        
        Args:
            system_prompt: System prompt for the chain
            human_prompt: Human prompt template
            
        Returns:
            Configured LangChain chain
        """
        self._ensure_initialized()
        
        template = ChatPromptTemplate([
            ("system", system_prompt),
            ("human", human_prompt),
        ])
        return template | self.llm | StrOutputParser()

    def _validate_inputs(self, jd_content: str, cv_content: str) -> None:
        """
        Validate input content for processing.
        
        Args:
            jd_content: Job description content
            cv_content: CV content
            
        Raises:
            ValueError: If inputs are invalid
        """
        if not jd_content or not jd_content.strip():
            raise ValueError("Job description content cannot be empty")
        
        if not cv_content or not cv_content.strip():
            raise ValueError("CV content cannot be empty")
        
        if len(jd_content.strip()) < config.min_content_length:
            raise ValueError(f"Job description content is too short (minimum {config.min_content_length} characters)")
        
        if len(cv_content.strip()) < config.min_content_length:
            raise ValueError(f"CV content is too short (minimum {config.min_content_length} characters)")

    def evaluate(self, jd_content: str, cv_content: str, candidate_mode: bool = False) -> Union[str, EvaluationResult]:
        """
        Evaluate JD vs CV using parallel chain processing.
        
        Args:
            jd_content: Job description content
            cv_content: CV content
            candidate_mode: If True, returns structured JSON result
            
        Returns:
            Either string evaluation or structured EvaluationResult
            
        Raises:
            ValueError: If inputs are invalid
            RuntimeError: If processing fails
        """
        try:
            self._validate_inputs(jd_content, cv_content)
            
            # Create parsing chains
            jd_chain = self._create_chain(
                Prompts.JD_PARSING_SYSTEM_PROMPT, 
                Prompts.JD_PARSING_PROMPT
            )
            cv_chain = self._create_chain(
                Prompts.RESUME_PARSING_SYSTEM_PROMPT, 
                Prompts.RESUME_PARSING_PROMPT
            )
            
            # Run parallel parsing
            parallel = RunnableParallel(
                jd_summary=jd_chain, 
                cv_summary=cv_chain
            )
            parsed_data = parallel.invoke({
                "jd_content": jd_content,
                "cv_content": cv_content
            })
            
            # Evaluate parsed data
            if candidate_mode:
                return self._evaluate_candidate_mode(parsed_data)
            else:
                return self._evaluate_hiring_mode(parsed_data)
                
        except Exception as e:
            raise RuntimeError(f"Evaluation failed: {str(e)}")

    def _evaluate_candidate_mode(self, parsed_data: Dict[str, str]) -> EvaluationResult:
        """
        Evaluate in candidate mode with structured JSON output.
        
        Args:
            parsed_data: Parsed JD and CV data
            
        Returns:
            Structured evaluation result
            
        Raises:
            RuntimeError: If JSON parsing fails
        """
        try:
            evaluation_chain = self._create_chain(
                Prompts.EVALUATION_SYSTEM_PROMPT_JSON, 
                Prompts.EVALUATION_PROMPT_JSON
            )
            
            json_output = evaluation_chain.invoke({
                "jd_summary": parsed_data["jd_summary"],
                "resume_summary": parsed_data["cv_summary"]
            })
            
            clean_json = self._clean_json_string(json_output)
            evaluation_data = json.loads(clean_json)
            
            # Add JD summary to result
            evaluation_data['jd_summary'] = parsed_data["jd_summary"]
            
            # Convert to EvaluationResult
            return EvaluationResult(
                candidate_name=evaluation_data.get("candidate_name", "Unknown"),
                job_title=evaluation_data.get("job_title", "Unknown"),
                overall_score=evaluation_data.get("overall_score", 0),
                experience_penalty=evaluation_data.get("experience_penalty", "No"),
                critical_penalties=evaluation_data.get("critical_penalties", []),
                positives=evaluation_data.get("positives", []),
                gaps=evaluation_data.get("gaps", []),
                recommendation=evaluation_data.get("recommendation", "Unknown"),
                jd_summary=evaluation_data.get("jd_summary", "")
            )
            
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Failed to parse evaluation JSON: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"Evaluation processing failed: {str(e)}")

    def _evaluate_hiring_mode(self, parsed_data: Dict[str, str]) -> str:
        """
        Evaluate in hiring mode with text output.
        
        Args:
            parsed_data: Parsed JD and CV data
            
        Returns:
            Text evaluation result
        """
        evaluation_chain = self._create_chain(
            Prompts.EVALUATION_SYSTEM_PROMPT, 
            Prompts.EVALUATION_PROMPT
        )
        
        return evaluation_chain.invoke({
            "jd_summary": parsed_data["jd_summary"],
            "resume_summary": parsed_data["cv_summary"]
        })

    def generate_suggestions(self, gaps: str) -> str:
        """
        Generate actionable CV improvement suggestions.
        
        Args:
            gaps: Comma-separated list of identified gaps
            
        Returns:
            Formatted suggestions
            
        Raises:
            ValueError: If gaps input is invalid
            RuntimeError: If suggestion generation fails
        """
        try:
            if not gaps or not gaps.strip():
                raise ValueError("Gaps input cannot be empty")
            
            suggestions_chain = self._create_chain(
                Prompts.SUGGESTIONS_SYSTEM_PROMPT,
                Prompts.SUGGESTIONS_HUMAN_PROMPT
            )
            
            return suggestions_chain.invoke({"gaps": gaps})
            
        except Exception as e:
            raise RuntimeError(f"Failed to generate suggestions: {str(e)}")

    def rewrite_cv(self, cv_content: str, suggestions: str, job_requirements: str) -> str:
        """
        Rewrite CV based on suggestions and job requirements.
        
        Args:
            cv_content: Original CV content
            suggestions: Improvement suggestions
            job_requirements: Job requirements context
            
        Returns:
            Rewritten CV content
            
        Raises:
            ValueError: If inputs are invalid
            RuntimeError: If CV rewrite fails
        """
        try:
            if not cv_content or not suggestions or not job_requirements:
                raise ValueError("All inputs (CV, suggestions, job requirements) are required")
            
            cv_chain = self._create_chain(
                Prompts.CV_REWRITE_SYSTEM_PROMPT,
                Prompts.CV_REWRITE_HUMAN_PROMPT
            )
            
            return cv_chain.invoke({
                "original_cv": cv_content,
                "suggestions": suggestions,
                "job_requirements": job_requirements
            })
            
        except Exception as e:
            raise RuntimeError(f"Failed to rewrite CV: {str(e)}")

    def json_to_markdown_report(self, evaluation_result: Union[Dict[str, Any], EvaluationResult]) -> str:
        """
        Convert evaluation result to markdown report format.
        
        Args:
            evaluation_result: Evaluation result (dict or EvaluationResult)
            
        Returns:
            Formatted markdown report
            
        Raises:
            ValueError: If evaluation result is invalid
        """
        try:
            # Handle both dict and EvaluationResult inputs
            if isinstance(evaluation_result, dict):
                job_title = evaluation_result.get("job_title", "N/A")
                overall_score = evaluation_result.get("overall_score", "N/A")
                gaps = evaluation_result.get("gaps", [])
            elif isinstance(evaluation_result, EvaluationResult):
                job_title = evaluation_result.job_title
                overall_score = evaluation_result.overall_score
                gaps = evaluation_result.gaps
            else:
                raise ValueError("evaluation_result must be a dict or EvaluationResult")
            
            # Build the gaps section
            gaps_block = (
                "- " + "\n- ".join(gaps) if gaps else
                "- No gaps detected"
            )
            
            return f"""
**Job Title:** {job_title}  
**Overall Match Score:** {overall_score} 
     
**Gaps:**
{gaps_block}
"""
            
        except Exception as e:
            raise ValueError(f"Failed to generate markdown report: {str(e)}")

    def _clean_json_string(self, json_string: str) -> str:
        """
        Clean JSON string by removing markdown code blocks.
        
        Args:
            json_string: Raw JSON string that may contain markdown formatting
            
        Returns:
            Cleaned JSON string
        """
        if not json_string:
            return ""
            
        # Remove markdown code blocks
        pattern = r'^```json\s*(.*?)\s*```$'
        cleaned_string = re.sub(pattern, r'\1', json_string, flags=re.DOTALL)
        
        # Remove any remaining markdown formatting
        cleaned_string = re.sub(r'^```\s*(.*?)\s*```$', r'\1', cleaned_string, flags=re.DOTALL)
        
        return cleaned_string.strip()

    def get_llm_status(self) -> Dict[str, Any]:
        """
        Get current LLM status and configuration.
        
        Returns:
            Dictionary with LLM status information
        """
        return {
            "initialized": self._is_initialized,
            "model": self.llm.model_name if self.llm else None,
            "temperature": self.llm.temperature if self.llm else None,
            "api_key_set": bool(self.llm.openai_api_key) if self.llm else False
        }