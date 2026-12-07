(() => {
    const btn = document.getElementById("voice-button");
    const panel = document.getElementById("voice-panel");
    const statusEl = document.getElementById("voice-status");
    const userBubble = document.getElementById("voice-user-bubble");
    const replyBubble = document.getElementById("voice-reply-bubble");
    const closeBtn = document.getElementById("voice-close-btn");

    const RecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!btn) return;

    if(!RecognitionCtor) {
        btn.disabled = true;
        btn.title = "Voice works in Chrome or Edge";
        return;
    }

    const urls = JSON.parse(document.getElementById("voice-urls-data")?.textContent || "{}");
    const immigration = JSON.parse(document.getElementById("voice-immigration-data")?.textContent || "{}");
    const pageResultEl = document.getElementById("voice-result-data");
    let cachedResult = pageResultEl ? JSON.parse(pageResultEl.textContent) : null;

    const costForm = document.getElementById("assignment-cost-form");
    const invalidateCachedResult = () => {
        cachedResult = null;
    };
    costForm?.addEventListener("input", invalidateCachedResult);
    costForm?.addEventListener("change", invalidateCachedResult);

    const gbpFormatter = new Intl.NumberFormat("en-GB", {
        style: "currency",
        currency: "GBP",
    });

    const formatGbp = (val) => gbpFormatter.format(Number(val));

    const showPanel = (statusText) => {
        if (!panel) return;
        panel.classList.remove("d-none");
        if (statusEl) statusEl.textContent = statusText;
    };

    const setReply = (text) => {
        if (replyBubble) replyBubble.textContent = text;
    };

    const speak = (text, onEndCallback) => {
        setReply(text);
        if (!("speechSynthesis" in window)) {
            if (onEndCallback) onEndCallback();
            return;
        }
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = "en-GB";
        if (onEndCallback) {
            utterance.onend = onEndCallback;
            utterance.onerror = onEndCallback; 
        }
        window.speechSynthesis.speak(utterance);
    };

    const buildCostSentence = (data, transcript) => {
        if (transcript.includes("year one") || transcript.includes("year 1")) {
            return `The Year 1 total cost is ${formatGbp(data.year_1_total_gbp)}.`;
        }
        if (transcript.includes("year two") || transcript.includes("year 2")) {
            return `The Year 2 total cost is ${formatGbp(data.year_2_total_gbp)}.`;
        }
        if (transcript.includes("multiple")) {
            return `The two-year cost is ${Number(data.multiple_of_home_pay).toFixed(2)} times home pay.`;
        }
        return `The two-year cost is ${formatGbp(data.two_year_total_gbp)}, which is ${Number(data.multiple_of_home_pay).toFixed(2)} times home pay.`;
    };

    const handleCostQuestion = async (transcript) => {
        if (cachedResult) {
            speak(buildCostSentence(cachedResult, transcript));
            return;
        }

        if (!costForm || !urls.cost_estimate_json) {
            speak("Open the cost estimate tab and ask again.");
            return;
        }

        try {
            const response = await fetch(urls.cost_estimate_json, {
                method: "POST",
                body: new FormData(costForm),
            });

            if (response.status === 400) {
                speak("Some inputs need fixing", () => costForm.submit());
                return;
            }

            if (!response.ok) {
                speak("Sorry, I couldn't calculate the estimate right now.");
                return;
            }

            const data = await response.json();
            cachedResult = data;
            speak(buildCostSentence(data, transcript), () => costForm.submit());
        } catch (e) {
            console.warn("Cost estimate JSON fetch failed:", e);
            speak("Sorry, I couldn't calculate the estimate right now.");
        }
    };

    const handleTranscript = async (rawText) => {
        const text = (rawText || "").toLowerCase().trim();
        if (userBubble) userBubble.textContent = text;
        if (statusEl) statusEl.textContent = "Answered";

        const hasNavVerb = text.includes("show") || text.includes("open") || text.includes("go to");
        if (hasNavVerb) {
            if (text.includes("immigration") && urls.immigration) {
                speak("Showing immigration.", () => {
                    window.location.href = urls.immigration;
                });
                return;
            }
            if (text.includes("cost") && urls.cost_estimate) {
                speak("Showing cost estimate.", () => {
                    window.location.href = urls.cost_estimate;
                });
                return;
            }
            if (text.includes("analytics")) {
                speak("Analytics is coming soon");
                return;
            }
        }

        if (text.includes("visa") || text.includes("route")) {
            const routeName = immigration.recommended_route;
            const totalText = immigration.total_gbp ? ` and the immigration cost is ${formatGbp(immigration.total_gbp)}` : "";
            speak(`The recommended route is ${routeName}${totalText}.`);
            return;
        }

        if (
            text.includes("total") ||
            text.includes("cost") ||
            text.includes("two year") ||
            text.includes("2-year") ||
            text.includes("2 year") ||
            text.includes("year one") ||
            text.includes("year 1") ||
            text.includes("year two") ||
            text.includes("year 2") ||
            text.includes("multiple")
        ) {
            await handleCostQuestion(text);
            return;
        }

        speak("Sorry, try asking for the total, a year, the visa, or say show immigration.");
    };

    closeBtn?.addEventListener("click", () => {
        panel?.classList.add("d-none");
        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }
    });

    btn.addEventListener("click", () => {
        showPanel("Listening…");
        if (userBubble) userBubble.textContent = "";
        setReply("");

        const recognition = new RecognitionCtor();
        recognition.lang = "en-GB";
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        recognition.onresult = (event) => {
            const transcript = event.results?.[0]?.[0]?.transcript || "";
            handleTranscript(transcript);
        };

        recognition.onerror = (event) => {
            const code = event?.error || "unknown";
            console.warn("SpeechRecognition error:", code);
            if (statusEl) statusEl.textContent = "Error";
            if (code === "not-allowed") {
                speak("Microphone access is blocked. Allow microphone permission in your browser settings and try again.");
                return;
            }
            if (code === "network") {
                speak("Speech recognition hit a network error. If you are in Brave, try Chrome or Edge.");
                return;
            }
            speak("Sorry, I couldn't hear you clearly.");
        };

        recognition.onend = () => {
            if (statusEl && statusEl.textContent === "Listening…") {
                statusEl.textContent = "Ready";
            }
        };

        recognition.start();
    });
})();