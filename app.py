

# app.py - Flask API for Adaptive Learning Orchestrator
# Clean version: Planner logs and Executor logs are not returned in API response.
# Uses flask-restx for Swagger UI.

from flask import Flask, request, jsonify
from flask_restx import Api, Resource, fields
import uuid
from problems_storage import ProblemsStorage
import planner, executor


app = Flask(__name__)
from flask_cors import CORS
CORS(app)

api = Api(app, version='1.0', title='Adaptive Learning Orchestrator',
          description='Planner + Executor assessment generation API')

ns_problems = api.namespace('api/problems', description='Problem CRUD')
ns_assess = api.namespace('api/assessments', description='Assessment generation')

# Models for Swagger
problem_model = api.model('MathProblem', {
    'id': fields.String(required=False, description='Problem ID'),
    'text': fields.String(required=True, description='Problem text'),
    'topic': fields.String(required=True, description='Topic'),
    'difficulty': fields.Integer(required=True, description='Difficulty 1-5'),
    'estimated_time_to_solve_minutes': fields.Integer(required=True, description='Estimated minutes'),
})

student_profile_model = api.model('StudentProfile', {
    'id': fields.String(required=True),
    'mastered_topics': fields.List(fields.String),
    'learning_goals': fields.List(fields.String),
})

assessment_request_model = api.model('AssessmentRequest', {
    'max_total_time_minutes': fields.Integer(required=True),
    'pedagogical_strategy': fields.String(required=True, description='REVIEW | NEW_TOPIC_INTRODUCTION | CHALLENGE'),
})

generate_model = api.model('GenerateInput', {
    'student_profile': fields.Nested(student_profile_model, required=True),
    'assessment_request': fields.Nested(assessment_request_model, required=True),
})

storage = ProblemsStorage()

# CRUD endpoints
@ns_problems.route('')
class ProblemsList(Resource):
    @ns_problems.marshal_list_with(problem_model)
    def get(self):
        """List all problems"""
        return storage.get_all()

    @ns_problems.expect(problem_model)
    @ns_problems.marshal_with(problem_model, code=201)
    def post(self):
        """Create a new problem"""
        data = api.payload
        if not data.get('id'):
            data['id'] = str(uuid.uuid4())
        storage.create(data)
        return data, 201

@ns_problems.route('/<string:problem_id>')
class ProblemItem(Resource):
    @ns_problems.marshal_with(problem_model)
    def get(self, problem_id):
        """Get a single problem by id"""
        p = storage.get(problem_id)
        if not p:
            api.abort(404, 'Problem not found')
        return p

    def delete(self, problem_id):
        """Delete a problem"""
        ok = storage.delete(problem_id)
        if not ok:
            api.abort(404, 'Problem not found')
        return {'deleted': problem_id}

    @ns_problems.expect(problem_model)
    @ns_problems.marshal_with(problem_model)
    def put(self, problem_id):
        """Update a problem"""
        data = api.payload
        data['id'] = problem_id
        ok = storage.update(problem_id, data)
        if not ok:
            api.abort(404, 'Problem not found')
        return data

# Assessment generation endpoint (no logs returned)
@ns_assess.route('/generate')
class GenerateAssessment(Resource):
    @ns_assess.expect(generate_model)
    def post(self):
        """Generate an assessment by running Planner -> Executor"""
        body = request.get_json(force=True)
        student_profile = body.get('student_profile', {})
        assessment_request = body.get('assessment_request', {})

        # Planner: produce an AssessmentPlan and reasoning log (we ignore log here)
        plan, _planner_log = planner.simple_planner(student_profile, assessment_request)

        # Executor: follow the plan and select problems (we ignore log here)
        generated, _executor_log = executor.execute_plan(plan, storage)

        # Build response WITHOUT logs
        response = {
            "assessment_id": str(uuid.uuid4()),
            "planner": {
                "plan": plan
            },
            "executor": {
                "generated_assessment": generated
            }
        }

        return jsonify(response)

if __name__ == '__main__':
    # run with debug=True while developing so you see errors in the console
    app.run(host='127.0.0.1', port=5000, debug=True)
