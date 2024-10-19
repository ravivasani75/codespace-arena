import { useState, useCallback } from 'react';
import axios from 'axios';

const AI_API_URL = process.env.REACT_APP_AI_API_URL || 'http://localhost:8002';

export const useAI = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [analysis, setAnalysis] = useState(null);

  // Analyze code for issues
  const analyzeCode = useCallback(async (code, language, analysisType = 'bugs') => {
    if (!code) return null;
    
    setIsLoading(true);
    try {
      const response = await axios.post(`${AI_API_URL}/analyze`, {
        code,
        language,
        analysis_type: analysisType
      });
      
      setAnalysis(response.data);
      return response.data;
    } catch (error) {
      console.error('AI analysis error:', error);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Convert natural language to code
  const naturalToCode = useCallback(async (description, language, context = null) => {
    if (!description) return null;
    
    setIsLoading(true);
    try {
      const response = await axios.post(`${AI_API_URL}/natural-to-code`, {
        description,
        language,
        context
      });
      
      return response.data;
    } catch (error) {
      console.error('AI natural-to-code error:', error);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  return {
    isLoading,
    analysis,
    analyzeCode,
    naturalToCode
  };
};
