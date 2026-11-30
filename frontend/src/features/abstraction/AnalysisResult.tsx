import type {RecommendationResponse } from "./types";

type AnalysisResultProps = {
    result: RecommendationResponse;
};

export default function AnalysisResult({
    result
}: AnalysisResultProps) {
    const { analysis, recommendations} = result;
    return(
        <section className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="mb-4 text-xl font-bold text-gray-900">
                分析結果
            </h2>

            <p className="mb-4 text-sm text-gray-600">
                {analysis.summary}
            </p>

            <div className="rounded-lg bg-green-50 p-4">
                <h3 className="mb-3 font-bold text-green-800">
                    抽出された特徴
                </h3>

                <div className="flex flex-wrap gap-2">
                    {analysis.features.map((feature, index) => (
                        <span
                            key={index}
                            className="rounded-full bg-green-100 px-3 py-1 text-sm text-green-800"
                        >
                            {feature}
                        </span>
                    ))}
                </div>

                <div className="mt-6">
                    <h3 className="mb-4 text-lg font-bold text-gray-900">
                        おすすめの趣味
                    </h3>

                    <div className="space-y-3">
                        {recommendations.map((recommendation) => (
                            <div 
                                key={recommendation.candidate_id}
                                className="rounded-lg border border-gray-200 p-4"
                            >
                                <h4 className="font-bold text-gray-900">
                                    {recommendation.name}
                                </h4>

                                <p className="mb-2 text-xs text-gray-500">
                                    {recommendation.domain}
                                </p>

                                <p className="text-sm text-gray-600">
                                    {recommendation.reason}
                                </p>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </section>
    );
}
