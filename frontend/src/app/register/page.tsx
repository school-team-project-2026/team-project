import AuthLayout from "@/features/auth/AuthLayout";
import RegisterForm from "@/features/auth/RegisterForm";

export default function RegisterPage() {
    return (
        <AuthLayout
            title="新規登録"
            description="趣味を通じて新しい世界を広げよう"
        >
            <RegisterForm />
        </AuthLayout>
    );
}