export type RecommendationRequest = {
    interest_text: string;
    liked_aspects?: string;
};

export type Analysis = {
    summary: string;
    features: string[];
    basis: "user_comment" | "general_characteristics";
};

export type Recommendation = {
    candidate_id: number;
    name: string;
    domain: string;
    recommendation_type: "same_genre" | "cross_genre" | "adventure";
    reason: string;
};
export type RecommendationResponse = {
    analysis: Analysis;
    recommendations: Recommendation[];
};

export type RecommendationHistory = 
    RecommendationResponse & {
        id: string;
        interest_text: string;
        liked_aspects: string | null;
        schema_version: 1;
        created_at: string;
    };