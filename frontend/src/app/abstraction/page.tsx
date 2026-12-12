import HobbyInput from "@/features/abstraction/HobbyInput";
import RecentRecommendationHistory from "@/features/abstraction/RecentRecommendationHistory"

export default function Abstraction_Home() {
  return (
    <div className="mx-auto mt-8 max-w-3xl">
      <HobbyInput />

      <RecentRecommendationHistory />
    </div>
  );
}