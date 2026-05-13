"""Candidate evaluation — MiniMax AI scoring."""

import json
import logging

import httpx

from config import DEFAULT_JD, MINIMAX_API_KEY, MINIMAX_GROUP_ID, MINIMAX_API_URL, EVAL_MODEL

log = logging.getLogger("boss-evaluator")


class CandidateEvaluator:
    """Evaluates candidates against job requirements using MiniMax AI.

    If MINIMAX_API_KEY is not configured, falls back to keyword-based scoring.
    For full AI evaluation, use Claude directly in the conversation
    and write scores back via boss_update_candidate.
    """

    def __init__(self):
        self._client = httpx.AsyncClient(timeout=30.0)

    async def evaluate(self, resume: dict, job_requirements: str = "") -> dict:
        """Evaluate a candidate's resume against job requirements using MiniMax AI.

        Returns:
            {score: 0-100, strengths: [], weaknesses: [], recommendation: str, summary: str}
        """
        if not MINIMAX_API_KEY or not MINIMAX_GROUP_ID:
            log.warning("MiniMax API key not configured, using fallback keyword matching")
            return self._fallback_evaluate(resume, job_requirements)

        resume_text = self._format_resume(resume)
        requirements = job_requirements or DEFAULT_JD

        # Build prompt for MiniMax
        prompt = f"""
你是一位资深的招聘专家，请根据以下岗位要求评估候选人的匹配度。

岗位要求：
{requirements}

候选人简历：
{resume_text}

请按照以下JSON格式输出评估结果：
{{
  "score": 0-100,
  "strengths": ["优势1", "优势2", ...],
  "weaknesses": ["劣势1", "劣势2", ...],
  "recommendation": "yes" | "maybe" | "no",
  "summary": "评估总结（不超过100字）"
}}

评分标准：
- 90-100分：非常匹配，强烈推荐
- 70-89分：匹配度较高，可以考虑
- 50-69分：基本匹配，需要进一步评估
- 0-49分：匹配度低，不建议考虑
"""

        try:
            response = await self._client.post(
                MINIMAX_API_URL,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {MINIMAX_API_KEY}",
                    "x-api-key": MINIMAX_API_KEY,
                },
                json={
                    "model": EVAL_MODEL,
                    "prompt": prompt,
                    "max_tokens": 1024,
                    "temperature": 0.7,
                    "group_id": MINIMAX_GROUP_ID,
                },
            )

            if response.status_code == 200:
                result = response.json()
                text = result.get("reply", "").strip()

                # Parse JSON response
                try:
                    if text.startswith("```json"):
                        text = text[7:-3].strip()
                    elif text.startswith("{"):
                        pass
                    else:
                        # Try to find JSON in response
                        import re

                        match = re.search(r"\{.*\}", text, re.DOTALL)
                        if match:
                            text = match.group(0)

                    data = json.loads(text)
                    return {
                        "score": int(data.get("score", 50)),
                        "strengths": data.get("strengths", ["需要人工评估"]),
                        "weaknesses": data.get("weaknesses", ["无明显风险"]),
                        "recommendation": data.get("recommendation", "maybe"),
                        "summary": data.get("summary", "评估完成"),
                    }
                except json.JSONDecodeError:
                    log.error(f"Failed to parse MiniMax response: {text}")

            log.error(f"MiniMax API error: {response.status_code} - {response.text}")
        except Exception as e:
            log.error(f"MiniMax API request failed: {e}")

        # Fallback to keyword matching if AI evaluation fails
        return self._fallback_evaluate(resume, job_requirements)

    def _fallback_evaluate(self, resume: dict, job_requirements: str = "") -> dict:
        """Fallback keyword-based evaluation when AI is unavailable."""
        resume_text = self._format_resume(resume).lower()
        score = 50
        strengths = []
        weaknesses = []

        positive_keywords = ["产品经理", "ai", "大模型", "saas", "b端", "需求分析", "prd", "数据分析"]
        negative_keywords = ["应届", "实习", "兼职"]

        for kw in positive_keywords:
            if kw in resume_text:
                score += 5
                strengths.append(f"包含关键词: {kw}")

        for kw in negative_keywords:
            if kw in resume_text:
                score -= 10
                weaknesses.append(f"包含风险词: {kw}")

        score = max(0, min(100, score))
        recommendation = "yes" if score >= 70 else "maybe" if score >= 50 else "no"

        return {
            "score": score,
            "strengths": strengths or ["需要人工评估"],
            "weaknesses": weaknesses or ["无明显风险"],
            "recommendation": recommendation,
            "summary": f"关键词匹配分数 {score}/100（简易评估，建议在对话中让 Claude 详细评估）",
        }

    def _format_resume(self, resume: dict) -> str:
        """Format resume dict into readable text."""
        parts = []
        if resume.get("name"):
            parts.append(f"姓名：{resume['name']}")
        if resume.get("education"):
            edu = resume["education"]
            if isinstance(edu, list):
                parts.append(f"教育：{'; '.join(edu)}")
            else:
                parts.append(f"教育：{edu}")
        if resume.get("skills"):
            parts.append(f"技能：{', '.join(resume['skills'])}")
        if resume.get("work_history"):
            parts.append("工作经历：")
            for w in resume["work_history"]:
                parts.append(f"  - {w}")
        if resume.get("project_experience"):
            parts.append("项目经验：")
            for p in resume["project_experience"]:
                parts.append(f"  - {p}")
        if resume.get("self_description"):
            parts.append(f"自我描述：{resume['self_description']}")
        if resume.get("full_text") and not resume.get("work_history"):
            parts.append(f"简历全文：{resume['full_text'][:2000]}")
        return "\n".join(parts)
