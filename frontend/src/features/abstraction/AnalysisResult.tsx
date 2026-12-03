import type {RecommendationResponse } from "./types";
import Link from "next/link";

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
                    <h2 className="mb-4 text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
                        おすすめの趣味
                    </h2>

                    <div className="space-y-3">
                        {recommendations.length === 0 ? (
                            <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-500">
                                条件に合う趣味が見つかりませんでした。
                                入力内容を変更して、もう一度お試しください。
                            </p>
                        ) : (
                            recommendations.map((recommendation) => (
                                <div 
                                    key={recommendation.candidate_id}
                                    className="rounded-xl border-gray-200 bg-white p-5 ahadow-sm"
                                >
                                    <h4 className="text-xl font-bold tracking-tight text-gray-900">
                                        {recommendation.name}
                                    </h4>
                                    <p className="mt-1 text-xs font-medium text-gray-500">
                                        {recommendation.domain}
                                    </p>
                                    <p className="mt-3 text-sm leading-relaxed text-gray-600">
                                        {recommendation.reason}
                                    </p>
                                    <Link
                                        href={`/search?query=${encodeURIComponent(recommendation.name)}`}
                                        className="mt-3 flex items-center justify-end gap-1 text-sm text-zinc-500 transition-colors hover:text-indigo-600 hover:underline dark:text-zinc-400"
                                    >
                                        関連する投稿を見る
                                        <span aria-hidden="true">→</span>
                                    </Link>
                                </div>
                            ))
                        )}
                    </div>
                </div>
            </div>
        </section>
    );
}
