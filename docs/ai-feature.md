# Scheduling assistant

A small nearest-example intent model classifies time-of-day phrases and matches provider specialties. The server then ranks database slots and returns at most five future, unbooked options. The patient explicitly chooses a slot. The booking API rechecks availability when it claims the slot.

An optional OpenAI Responses API adapter (default `gpt-4.1-mini`) reorders the shortlist. It receives only the extracted scheduling preferences and candidate IDs, specialties and hours. The original message, patient's identity, provider names and appointment reasons stay within SmartCare. The service asks OpenAI to turn response storage off. The server accepts a ranking only when it contains exactly the existing candidate IDs, each once. Users see a fixed message and the slot data from the database.

Without an API key the local model works independently. The five-second external request timeout, transport errors and invalid rankings fall back to local results. When no times are available, the assistant returns an empty state. It supplies scheduling recommendations only.

Local evaluation covers morning, after lunch, after work and an unspecified preference. Integration tests validate the external request's data minimization, simulated successful ranking, invalid-ID fallback, simulated outage and empty schedule. Live provider output and evaluation with external users remain pending. The small English-only example set is weaker on dialects, exact dates, exclusions, multi-part requests and underrepresented phrasings. The standard provider list remains available for manual browsing.
