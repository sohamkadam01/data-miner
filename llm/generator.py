from typing import List, Dict, Optional
import openai
from transformers import pipeline
import torch

from config import settings, LLMProvider
from .prompts import PROMPT_TEMPLATES

class LLMAnswerGenerator:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        
        if self.provider == LLMProvider.OPENAI:
            openai.api_key = settings.OPENAI_API_KEY
        elif self.provider == LLMProvider.LOCAL:
            # Use local model
            self.generator = pipeline(
                'text-generation',
                model=settings.LOCAL_MODEL_PATH or 'microsoft/phi-2',
                device=0 if torch.cuda.is_available() else -1
            )
    
    async def generate_answer(self, query: str, context_docs: List[Dict]) -> Dict:
        """Generate answer using LLM based on retrieved context"""
        
        # Prepare context
        context = "\n\n".join([
            f"Document {i+1}: {doc['title']}\n{doc['content'][:500]}"
            for i, doc in enumerate(context_docs[:3])
        ])
        
        prompt = PROMPT_TEMPLATES['qa'].format(
            context=context,
            question=query
        )
        
        if self.provider == LLMProvider.OPENAI:
            return await self._generate_openai(prompt)
        elif self.provider == LLMProvider.ANTHROPIC:
            return await self._generate_anthropic(prompt)
        else:
            return self._generate_local(prompt)
    
    async def _generate_openai(self, prompt: str) -> Dict:
        """Generate using OpenAI"""
        try:
            response = await openai.ChatCompletion.acreate(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful knowledge assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            return {
                'answer': response.choices[0].message.content,
                'model': 'gpt-3.5-turbo',
                'tokens': response.usage.total_tokens
            }
        except Exception as e:
            return {'error': str(e), 'answer': 'Failed to generate answer'}
    
    def _generate_local(self, prompt: str) -> Dict:
        """Generate using local model"""
        try:
            response = self.generator(
                prompt,
                max_length=700,
                temperature=0.7,
                do_sample=True,
                pad_token_id=self.generator.tokenizer.eos_token_id
            )
            
            generated_text = response[0]['generated_text']
            # Extract just the answer part
            answer = generated_text.replace(prompt, '').strip()
            
            return {
                'answer': answer,
                'model': 'phi-2',
                'tokens': len(answer.split())
            }
        except Exception as e:
            return {'error': str(e), 'answer': 'Failed to generate answer'}

    async def summarize(self, text: str, max_length: int = 200) -> str:
        """Generate summary of text"""
        prompt = PROMPT_TEMPLATES['summary'].format(
            text=text[:2000],
            max_length=max_length
        )
        
        if self.provider == LLMProvider.OPENAI:
            response = await self._generate_openai(prompt)
            return response.get('answer', text[:max_length])
        else:
            # Simple extractive summary for local
            return text[:max_length] + "..."

llm_generator = LLMAnswerGenerator()