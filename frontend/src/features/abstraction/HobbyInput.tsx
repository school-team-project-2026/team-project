"use client";
import { useRouter } from "next/navigation";
import {useState} from "react";
import { createRecommendationHistory } from "./api";


export default function HobbyInput(){
    const router = useRouter();

    const [hobby, setHobby] = useState("");
    const [reason, setReason ] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const handleAnalyze = async() =>{
        if (!hobby.trim() || isLoading) return;

        if(hobby.length > 200 || reason.length > 1000){
            setError("入力文字数の上限を超えています。");
            return;
        }

        setIsLoading(true);
        setError(null);

        try{
            const data = await createRecommendationHistory({
                interest_text: hobby.trim(),
                liked_aspects: reason.trim() || undefined,
            });

            sessionStorage.setItem(
                "abstractionResult",
                JSON.stringify({
                    historyId:data.id,
                    hobby: hobby.trim(),
                    reason: reason.trim(),
                    result: data,
                })
            );

            router.push("/abstraction/result");
        }catch (error) {
            if (error instanceof Error){
                setError(error.message);
            }else{
                setError("分析に失敗しました。");
            }
        }finally {
            setIsLoading(false);
        }
    };

    return (
        <section className="rounded-xl bg-white p-6 shadow-sm">
            <h2 className="mb-2 text-xl font-bold text-gray-900">
                あなたの「好き」を深掘りしよう
            </h2>

            <p className="mb-6 text-sm text-gray-500">
                趣味を入力してください。
                好きな理由を入力すると、よりあなたに合った趣味を推薦できます。
            </p>

            <div className="space-y-5">
                <div>
                    <label
                        htmlFor="hobby"
                        className="mb-2 block text-sm font-medium"
                    >
                        趣味の名前
                        <span className="ml-2 text-xs text-red-500">
                            (必須)
                        </span>
                    </label>

                    <input
                        id="hobby"
                        type="text"
                        value={hobby}
                        onChange={(e) => setHobby(e.target.value)}
                        maxLength={200}
                        placeholder="例：プログラミング"
                        className="w-full rounded-lg border border-gray-300 p-3"
                    />

                    <p className="mt-1 text-right text-xs text-zinc-500">
                        {hobby.length} / 200文字
                    </p>

                    {hobby.length >= 200 &&(
                        <p className="mt-1 text-xs text-amber-600">
                            趣味は最大200文字まで入力できます。
                        </p>
                    )}
                </div>

                <div>
                    <label
                        htmlFor="reason"
                        className="mb-2 block text-sm font-medium"
                    >
                        その趣味が好きな理由
                        <span className="ml-2 text-xs text-zinc-500">
                            (任意)
                        </span>
                    </label>

                    <textarea
                        id="reason"
                        value={reason}
                        onChange={(e) => setReason(e.target.value)}
                        maxLength={1000}
                        placeholder="例：自分で問題を解決するのが楽しいから"
                        rows={4}
                        className="w-full rounded-lg border border-gray-300 p-3"
                    />

                    <p className="mt-1 text-right text-xs text-zinc-500">
                        {reason.length} / 1000文字
                    </p>

                    {reason.length >= 1000 && (
                        <p className="mt-1 text-xs text-amber-600">
                            好きな理由は最大1000文字まで入力できます。
                        </p>
                    )}
                </div>

                <button
                    type="button"
                    disabled={isLoading || !hobby.trim()}
                    className="rounded-lg bg-green-700 px-6 py-3 font-medium text-white hover:bg-green-800 disabled:cursor-not-allowed disabled:opacity-50"
                    onClick={handleAnalyze}
                >
                    {isLoading ? "分析中..." : "趣味を分析する"}
                </button>

                {error && (
                    <p className="mt-2 text-sm text-red-500">
                        {error}
                    </p>
                )}
            </div>
        </section>
    )
}