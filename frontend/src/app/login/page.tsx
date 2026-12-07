import AuthLayout from "@/features/auth/AuthLayout";
import LoginForm from "@/features/auth/LoginForm";

export default function LoginPage() {
    return (
        <AuthLayout
            title="ログイン"
            description="趣味を通じて新しい世界を見つけよう"
        >
            <LoginForm />
        </AuthLayout>
    );
}