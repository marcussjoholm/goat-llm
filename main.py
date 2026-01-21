import os
import argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from prompts import system_prompt
from call_function import available_functions, call_function


parser = argparse.ArgumentParser(description="Chatbot")
parser.add_argument("user_prompt", type=str, help="User prompt")
parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
args = parser.parse_args()

messages = [types.Content(role="user", parts=[types.Part(text=args.user_prompt)])]

load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")

if api_key is None:
    raise RuntimeError("GEMINI_API_KEY missing")

client = genai.Client(api_key=api_key)

finished = False
for _ in range(20):
    res = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=messages,
        config=types.GenerateContentConfig(system_instruction=system_prompt, temperature=0, tools=[available_functions]),
    )

    for candidate in res.candidates:
        if candidate.content:
            messages.append(candidate.content)

    if res.usage_metadata is None:
        raise RuntimeError("Failed to get response from LLM")

    if args.verbose:
        print(f"User prompt: {args.user_prompt}")
        print(f"Prompt tokens: {res.usage_metadata.prompt_token_count}")
        print(f"Response tokens: {res.usage_metadata.candidates_token_count}")

    if res.function_calls:
        function_results = []
        for function_call in res.function_calls:
            function_call_result = call_function(function_call, args.verbose)

            if (
                not function_call_result.parts
                or not function_call_result.parts[0].function_response
                or not function_call_result.parts[0].function_response.response
            ):
                raise RuntimeError(f"Empty function response for {function_call.name}")
            if args.verbose:
                print(f"-> {function_call_result.parts[0].function_response.response}")
            function_results.append(function_call_result.parts[0])

        messages.append(types.Content(role="user", parts=function_results))
    else:
        print(f"Response: {res.text}")
        finished = True
        break

if not finished:
    print("Conversation did not finish in 20 iterations")
    sys.exit(1)

# def main():
#     print("Hello from goat-llm!")


# if __name__ == "__main__":
#     main()
