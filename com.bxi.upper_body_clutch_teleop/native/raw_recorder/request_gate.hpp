#pragma once
#include <cstdint>
#include <string>

enum class RequestDecision { duplicate, busy, missing, stale, toggle };

// Consume each new event exactly once. Transitional states never queue it.
inline RequestDecision decide_request(const std::string &state, int64_t session,
                                      int64_t sequence, int64_t requested_ns,
                                      int64_t now_ns, int64_t max_age_ns,
                                      int64_t &last_session, int64_t &last_sequence) {
    if (session == last_session && sequence <= last_sequence)
        return RequestDecision::duplicate;
    const bool missing = session == last_session && last_sequence && sequence != last_sequence + 1;
    last_session = session;
    last_sequence = sequence;
    if (state == "STARTING" || state == "FINALIZING") return RequestDecision::busy;
    if (missing) return RequestDecision::missing;
    if (now_ns < requested_ns || now_ns - requested_ns > max_age_ns) return RequestDecision::stale;
    return RequestDecision::toggle;
}
