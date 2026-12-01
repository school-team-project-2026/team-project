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
                        {recommendations.length === 0 ? (
                            <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-500">
                                条件に合う趣味が見つかりませんでした。
                                入力内容を変更して、もう一度お試しください。
                            </p>
                        ) : (
                            recommendations.map((recommendation) => (
                                <div key={recommendation.candidate_id}>
                                    <h4>{recommendation.name}</h4>
                                    <p>{recommendation.domain}</p>
                                    <p>{recommendation.reason}</p>
                                </div>
                            ))
                        )}
                    </div>
                </div>
            </div>
        </section>
    );
}
