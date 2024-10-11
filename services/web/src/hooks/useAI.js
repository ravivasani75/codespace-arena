import { useState, useCallback } from 'react';
import axios from 'axios';

const AI_API_URL = process.env.REACT_APP_AI_API_URL || 'http://localhost:8002';

export const useAI = () => {
  const [suggestions, setSuggestions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [analysis, setAnalysis] = useState(null);

  // Get code completion suggestions
  const getCompletions = useCallback(async (code, language, cursorPosition) => {
    if (!code || !cursorPosition) return;
    
    setIsLoading(true);
    try {
      const response = await axios.post(`${AI_API_URL}/complete`, {
        code,
        language,
        cursor_position: cursorPosition,
        context_lines: 10
      });
      
      setSuggestions(response.data.suggestions || []);
      return response.data.suggestions;
    } catch (error) {
      console.error('AI completion error:', error);
      setSuggestions([]);
      return [];
    } finally {
      setIsLoading(false);
    }
  }, []);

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

  // Clear suggestions
  const clearSuggestions = useCallback(() => {
    setSuggestions([]);
  }, []);

  return {
    suggestions,
    isLoading,
    analysis,
    getCompletions,
    analyzeCode,
    naturalToCode,
    clearSuggestions
  };
};
