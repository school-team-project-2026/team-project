export type RecommendationRequest = {
    interest_text: string;
    liked_aspects?: string;
};

export type Analysis = {
    summary: string;
    features: string[];
    basis: string;
};

export type Recommendation = {
    candidate_id: number;
    name: string;
    domain: string;
    recommendation_type: string;
    reason: string;
};

export type RecommendationResponse = {
    analysis: Analysis;
    recommendations: Recommendation[];
};