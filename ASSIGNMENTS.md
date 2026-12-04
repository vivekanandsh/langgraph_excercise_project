# LangGraph Parallel-Workflow Assignment

## Overview

You have been given a working LangGraph project - **Mental Wellness Practice
Suggester** - as your reference implementation. Your task is to build your own
unique use case using the same framework and graph pattern.

Study `mental_wellness_graph.py` carefully. Your graph must follow a similar
structure:

```text
[User Input] -> [Understand / Classify Input]
                     |
                     +-> [Specialist Node 1] --+
                     +-> [Specialist Node 2] --+-> [Decision Node] -> [Conditional Final Output]
                     +-> [Specialist Node 3] --+
```

---

## What You Must Build

Using the same LangGraph patterns from the reference code:

- `StateGraph` - to create the graph
- A Pydantic state model - to define data fields
- Node functions - each node must do one clear job
- At least 3 parallel specialist nodes
- One decision node that reads all specialist outputs
- One conditional routing function
- At least 2 possible final output nodes
- `ChatOpenAI` - for LLM-based reasoning
- A `run_<your_project>()` function - as the main entry point

Your graph should not copy the mental wellness use case. Use the same pattern,
but build your assigned project.

---

## Submission Steps

1. Fork or clone this repo to your local machine.
2. Create your own Python file, for example `resume_review_graph.py`.
3. Do not modify `mental_wellness_graph.py`.
4. Build your assigned use case using the same LangGraph structure.
5. Test it end-to-end with your OpenAI key.
6. Push your code to a new public GitHub repository under your own account.
7. Share the GitHub link in the Excel sheet shared on WhatsApp.

Your repo must contain:

- Your LangGraph `.py` file
- A `requirements.txt`
- A `.env.example` file
- A `.gitignore`
- A `README.md` explaining what your graph does and how to run it

Never commit your real `.env` file or API key.

---

## Individual Assignments

---

### 1. Sushanth Arunachalam - Pull Request Reviewer Graph

**Use Case:** A developer pastes a code diff and a short description of the
change. The graph reviews the pull request from three angles and gives a verdict.

**Specialist Node 1 - `review_code_quality`**
- Check readability, naming, duplication, and structure.

**Specialist Node 2 - `review_test_coverage`**
- Identify missing tests and untested edge cases.

**Specialist Node 3 - `review_security_risks`**
- Look for unsafe input handling, secrets, or risky dependencies.

**Decision Node:** Decide whether the pull request can be approved or needs changes.

**Final Nodes:** `approve_with_comments` and `request_changes_report`.

---

### 2. Nandhini Rajasekaran - Job Offer Evaluator Graph

**Use Case:** A user describes a job offer and their current situation. The
graph evaluates the offer and recommends what to do next.

**Specialist Node 1 - `evaluate_compensation`**
- Assess salary, bonus, and benefits against the user's expectations.

**Specialist Node 2 - `evaluate_growth_potential`**
- Assess learning opportunities, role scope, and career progression.

**Specialist Node 3 - `evaluate_work_life_fit`**
- Assess commute, flexibility, working hours, and culture signals.

**Decision Node:** Decide whether the offer is strong enough to accept or should be negotiated.

**Final Nodes:** `offer_acceptance_summary` and `offer_negotiation_plan`.

---

### 3. Jyoti Sinha - Essay Feedback Graph

**Use Case:** A student pastes an essay and its topic. The graph reviews the
essay and returns targeted feedback.

**Specialist Node 1 - `check_grammar_and_clarity`**
- Find grammar mistakes, wordy sentences, and unclear phrasing.

**Specialist Node 2 - `check_structure_and_flow`**
- Review the introduction, paragraph order, transitions, and conclusion.

**Specialist Node 3 - `check_argument_strength`**
- Assess whether claims are supported with reasons and evidence.

**Decision Node:** Decide whether the essay needs a light polish or a major revision.

**Final Nodes:** `essay_polish_suggestions` and `essay_revision_plan`.

---

### 4. Manazir Hasan Chishti - Loan Application Screener Graph

**Use Case:** A user provides an applicant's income, expenses, existing loans,
and the loan amount requested. The graph screens the application.

**Specialist Node 1 - `assess_income_stability`**
- Review income level, job type, and consistency of earnings.

**Specialist Node 2 - `assess_debt_burden`**
- Compare existing EMIs and expenses with monthly income.

**Specialist Node 3 - `assess_repayment_capacity`**
- Estimate whether the requested loan amount and tenure are affordable.

**Decision Node:** Decide whether the application is low risk or needs manual review.

**Final Nodes:** `pre_approval_summary` and `manual_review_report`.

---

### 5. John Felix - Email Triage Graph

**Use Case:** A user pastes an incoming email. The graph analyzes it and decides
how the user should handle it.

**Specialist Node 1 - `detect_email_urgency`**
- Identify deadlines, escalation signals, and time sensitivity.

**Specialist Node 2 - `detect_sender_intent`**
- Work out what the sender actually wants (request, complaint, FYI, approval).

**Specialist Node 3 - `extract_required_actions`**
- List the concrete actions the user is expected to take.

**Decision Node:** Decide whether the email needs an immediate reply or can be handled later.

**Final Nodes:** `immediate_reply_draft` and `follow_up_task_note`.

---

### 6. Ashok Jadhav - Sales Lead Qualifier Graph

**Use Case:** A salesperson pastes notes from a first conversation with a
prospect. The graph qualifies the lead.

**Specialist Node 1 - `assess_budget_fit`**
- Check whether the prospect can afford the product or service.

**Specialist Node 2 - `assess_need_and_urgency`**
- Check how strong the problem is and how soon they want it solved.

**Specialist Node 3 - `assess_decision_authority`**
- Check whether the contact can make or influence the buying decision.

**Decision Node:** Decide whether the lead is hot or should be nurtured.

**Final Nodes:** `hot_lead_action_plan` and `lead_nurture_plan`.

---

### 7. Pradnya Dusane - Student Performance Advisor Graph

**Use Case:** A teacher or parent describes a student's marks, attendance, and
study routine. The graph assesses how the student is doing.

**Specialist Node 1 - `analyze_academic_scores`**
- Identify strong and weak subjects and the trend in marks.

**Specialist Node 2 - `analyze_attendance_and_participation`**
- Review attendance, class engagement, and assignment completion.

**Specialist Node 3 - `analyze_study_habits`**
- Review study time, revision routine, and distractions.

**Decision Node:** Decide whether the student is on track or needs extra support.

**Final Nodes:** `enrichment_plan` and `academic_support_plan`.

---

### 8. Md Ahtesham - Cloud Cost Reviewer Graph

**Use Case:** A user describes their cloud setup and monthly bill. The graph
reviews where the money is going and how to reduce it.

**Specialist Node 1 - `review_compute_costs`**
- Look for oversized, idle, or always-on servers and containers.

**Specialist Node 2 - `review_storage_costs`**
- Look for unused volumes, old backups, and wrong storage tiers.

**Specialist Node 3 - `review_network_and_data_transfer`**
- Look for expensive data transfer, load balancers, and cross-region traffic.

**Decision Node:** Decide whether the setup needs quick tuning or a major optimization effort.

**Final Nodes:** `quick_savings_checklist` and `cost_optimization_roadmap`.

---

### 9. Vivekanand Hiremath - Release Readiness Graph

**Use Case:** A release manager pastes the test summary, open defect list, and
deployment notes for an upcoming release. The graph makes a go / no-go call.

**Specialist Node 1 - `check_test_results`**
- Review pass rate, failed tests, and untested areas.

**Specialist Node 2 - `check_open_defects`**
- Review open bugs by severity and customer impact.

**Specialist Node 3 - `check_deployment_readiness`**
- Review rollback plan, monitoring, and environment readiness.

**Decision Node:** Decide whether the release is a go or a no-go.

**Final Nodes:** `go_release_checklist` and `no_go_remediation_plan`.

---

### 10. Manisha Shegade - Employee Onboarding Planner Graph

**Use Case:** An HR partner provides a new joiner's role, experience level, and
team. The graph prepares the onboarding plan.

**Specialist Node 1 - `plan_role_training`**
- List the skills, tools, and domain knowledge the new joiner must learn.

**Specialist Node 2 - `plan_access_and_setup`**
- List accounts, hardware, software, and permissions to arrange.

**Specialist Node 3 - `plan_team_introductions`**
- Suggest people to meet, a buddy, and the first team rituals to join.

**Decision Node:** Decide whether the new joiner needs a standard or an extended onboarding.

**Final Nodes:** `standard_onboarding_plan` and `extended_onboarding_plan`.

---

### 11. Bhupender Singh Negi - Property Evaluation Graph

**Use Case:** A home buyer describes a flat or house they are considering -
location, price, size, and age. The graph evaluates the property.

**Specialist Node 1 - `evaluate_location`**
- Assess connectivity, nearby amenities, and neighbourhood quality.

**Specialist Node 2 - `evaluate_price_and_value`**
- Assess whether the asking price is fair for the size and area.

**Specialist Node 3 - `evaluate_property_condition`**
- Assess building age, maintenance, and likely repair costs.

**Decision Node:** Decide whether the property is a good buy or should be approached with caution.

**Final Nodes:** `purchase_recommendation` and `property_caution_report`.

---

### 12. Barnali Sarma Biswal - Movie Night Recommender Graph

**Use Case:** A user describes their mood, who they are watching with, and how
much time they have. The graph recommends what to watch.

**Specialist Node 1 - `suggest_comfort_pick`**
- Suggest an easy, feel-good movie that matches the mood.

**Specialist Node 2 - `suggest_acclaimed_pick`**
- Suggest a highly rated movie in a genre the user likes.

**Specialist Node 3 - `suggest_hidden_gem`**
- Suggest a lesser-known movie the user probably has not seen.

**Decision Node:** Decide whether the user wants one movie for tonight or a weekend watchlist.

**Final Nodes:** `single_movie_recommendation` and `weekend_watchlist`.

---

### 13. Sagar Khan - Car Buying Advisor Graph

**Use Case:** A user shares their budget, family size, daily travel, and city.
The graph advises what kind of car to buy.

**Specialist Node 1 - `assess_budget_and_financing`**
- Work out a realistic price range and a comfortable EMI.

**Specialist Node 2 - `assess_usage_needs`**
- Match body type, seating, and fuel type to how the car will be used.

**Specialist Node 3 - `assess_running_costs`**
- Estimate fuel, insurance, and maintenance costs.

**Decision Node:** Decide whether the user should buy a new car or a used car.

**Final Nodes:** `new_car_recommendation` and `used_car_recommendation`.

---

### 14. Raja Annabathin - Phishing Email Detector Graph

**Use Case:** A user pastes a suspicious email they received. The graph checks
it for signs of phishing and tells the user what to do.

**Specialist Node 1 - `analyze_sender_details`**
- Check the sender name, address, and domain for mismatches.

**Specialist Node 2 - `analyze_links_and_attachments`**
- Check for misleading links, shortened URLs, and risky attachments.

**Specialist Node 3 - `analyze_pressure_tactics`**
- Check for urgency, threats, rewards, and requests for sensitive data.

**Decision Node:** Decide whether the email looks safe or suspicious.

**Final Nodes:** `safe_email_note` and `phishing_warning_report`.

---

### 15. Bejoy - Product Comparison Graph

**Use Case:** A shopper names two products they are choosing between and what
they will use them for. The graph compares them.

**Specialist Node 1 - `compare_price_and_value`**
- Compare price, offers, and long-term value for money.

**Specialist Node 2 - `compare_features`**
- Compare the features that matter for the user's stated use.

**Specialist Node 3 - `compare_reliability_and_support`**
- Compare build quality, warranty, and after-sales service.

**Decision Node:** Decide whether there is a clear winner or it is a close call.

**Final Nodes:** `clear_winner_recommendation` and `detailed_tradeoff_report`.

---

### 16. Suraj Shetty - News Article Analyzer Graph

**Use Case:** A user pastes a news article. The graph analyzes how trustworthy
it is and what the reader should take away.

**Specialist Node 1 - `summarize_key_facts`**
- Extract the main claims, numbers, and people involved.

**Specialist Node 2 - `detect_bias_and_tone`**
- Identify loaded language, one-sided framing, and emotional tone.

**Specialist Node 3 - `check_evidence_and_sources`**
- Check whether claims are backed by named sources or data.

**Decision Node:** Decide whether the article is reliable or questionable.

**Final Nodes:** `reliable_news_brief` and `fact_check_warning`.

---

### 17. Ada Khan - Gift Recommender Graph

**Use Case:** A user describes the person they are buying for, the occasion, and
their budget. The graph recommends gifts.

**Specialist Node 1 - `suggest_practical_gift`**
- Suggest something useful for the person's daily life.

**Specialist Node 2 - `suggest_sentimental_gift`**
- Suggest something personal and emotionally meaningful.

**Specialist Node 3 - `suggest_experience_gift`**
- Suggest an activity or experience instead of an object.

**Decision Node:** Decide whether the budget calls for a budget-friendly or a premium gift guide.

**Final Nodes:** `budget_gift_guide` and `premium_gift_guide`.

---

### 18. Surbhi Kumari - Research Paper Summarizer Graph

**Use Case:** A user pastes the abstract or full text of a research paper. The
graph breaks it down and summarizes it at the right level.

**Specialist Node 1 - `extract_problem_and_method`**
- Explain the problem being solved and the approach used.

**Specialist Node 2 - `extract_key_findings`**
- Pull out the main results and numbers.

**Specialist Node 3 - `extract_limitations`**
- Identify weaknesses, assumptions, and open questions.

**Decision Node:** Decide whether the reader needs a plain-language summary or a technical deep dive.

**Final Nodes:** `plain_language_summary` and `technical_deep_dive`.

---

### 19. Jayesh - Startup Pitch Evaluator Graph

**Use Case:** A founder pastes their startup pitch. The graph evaluates it the
way an investor would.

**Specialist Node 1 - `evaluate_market_opportunity`**
- Assess the problem, target customer, and market size.

**Specialist Node 2 - `evaluate_business_model`**
- Assess pricing, revenue streams, and unit economics.

**Specialist Node 3 - `evaluate_team_and_execution`**
- Assess founder strengths, traction, and execution risks.

**Decision Node:** Decide whether the pitch is investor-ready or needs rework.

**Final Nodes:** `investor_ready_summary` and `pitch_improvement_plan`.

---

### 20. Sourabh Kale - LLM Response Evaluator Graph

**Use Case:** A user pastes a question and the answer an AI model gave. The
graph evaluates the quality of the answer.

**Specialist Node 1 - `check_factual_accuracy`**
- Flag claims that look wrong, unsupported, or made up.

**Specialist Node 2 - `check_relevance_and_completeness`**
- Check whether the answer actually addresses the full question.

**Specialist Node 3 - `check_tone_and_safety`**
- Check for inappropriate tone, bias, or unsafe advice.

**Decision Node:** Decide whether the answer passes or should be regenerated.

**Final Nodes:** `approved_response_report` and `regeneration_feedback`.

---

### 21. Saurabh Tomar - Career Switch Advisor Graph

**Use Case:** A user describes their current role and the role they want to
move into. The graph assesses how ready they are to switch.

**Specialist Node 1 - `analyze_transferable_skills`**
- Identify existing skills that carry over to the target role.

**Specialist Node 2 - `analyze_skill_gaps`**
- Identify what is missing for the target role.

**Specialist Node 3 - `analyze_market_demand`**
- Assess hiring demand and entry routes for the target role.

**Decision Node:** Decide whether the user can switch now or should upskill first.

**Final Nodes:** `direct_switch_plan` and `upskilling_roadmap`.

---

### 22. Prashant Bhopate - Change Request Evaluator Graph

**Use Case:** An engineer describes a planned change to a production system. The
graph evaluates the change request before it is approved.

**Specialist Node 1 - `assess_business_impact`**
- Identify affected users, services, and downtime.

**Specialist Node 2 - `assess_technical_risk`**
- Identify what could break and how likely it is.

**Specialist Node 3 - `assess_rollback_readiness`**
- Check whether there is a tested way to undo the change.

**Decision Node:** Decide whether this is a standard change or a high-risk change.

**Final Nodes:** `standard_change_approval` and `high_risk_review_package`.

---

### 23. Vijaya - Kids Activity Planner Graph

**Use Case:** A parent shares their child's age, interests, and the time
available. The graph plans activities for the child.

**Specialist Node 1 - `suggest_creative_activity`**
- Suggest an art, craft, or storytelling activity.

**Specialist Node 2 - `suggest_physical_activity`**
- Suggest a game or movement activity suited to the child's age.

**Specialist Node 3 - `suggest_learning_activity`**
- Suggest a fun activity that teaches something new.

**Decision Node:** Decide whether the parent needs a quick activity or a full-day plan.

**Final Nodes:** `quick_activity_card` and `full_day_activity_plan`.

---

### 24. Yash - Podcast Episode Planner Graph

**Use Case:** A creator provides a podcast topic and their audience. The graph
plans the episode.

**Specialist Node 1 - `research_topic_angles`**
- Find the most interesting angles and talking points.

**Specialist Node 2 - `draft_discussion_questions`**
- Write questions that would drive a good conversation.

**Specialist Node 3 - `plan_episode_segments`**
- Propose an intro, main segments, and an outro with timings.

**Decision Node:** Decide whether this should be a short solo episode or a long interview episode.

**Final Nodes:** `solo_episode_outline` and `interview_episode_outline`.

---

## Evaluation Criteria

| Criteria | Points |
|---|---:|
| Code follows the same LangGraph structure as `mental_wellness_graph.py` | 20 |
| Uses Pydantic state, `StateGraph`, nodes, edges, and conditional routing correctly | 20 |
| Includes at least 3 parallel specialist nodes | 15 |
| Decision node reads all specialist outputs before routing | 15 |
| Graph runs end-to-end without errors | 10 |
| `README.md` clearly explains the use case and how to run it | 10 |
| GitHub repo is public, clean, and has `.env.example` with no real API key | 10 |
| **Total** | **100** |

---

## Tips

- Run `mental_wellness_graph.py` first before building your own graph.
- Keep every node focused on one responsibility.
- Add one state field for each important output.
- Use `messages: Annotated[list, operator.add]` if you want to track node logs.
- Make your decision node return structured JSON when possible.
- Test simple inputs before testing complex examples.
- Do not push `.env`, `venv`, or `__pycache__` to GitHub.

---

*Deadline and submission link: shared on WhatsApp. Post your GitHub URL in the Excel sheet.*
